import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import plotly.express as px
import plotly.graph_objects as go
from scipy.stats import f_oneway, zscore
from sklearn.decomposition import PCA
from sklearn.impute import SimpleImputer, KNNImputer
from sklearn.ensemble import IsolationForest
from sklearn.cluster import KMeans, DBSCAN
from sklearn.preprocessing import StandardScaler
from fpdf import FPDF
import dash
import dash_core_components as dcc
import dash_html_components as html
from dash.dependencies import Input, Output
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class AutoEDA:
    def __init__(self, dataset: pd.DataFrame, scaler=None, imputer=None, anomaly_method='isolation_forest', cluster_method='kmeans'):
        self.dataset = dataset.copy()
        self.numeric_cols = dataset.select_dtypes(exclude='object').columns
        self.categorical_cols = dataset.select_dtypes(include='object').columns
        self.scaler = scaler if scaler else StandardScaler()
        self.imputer = imputer if imputer else SimpleImputer(strategy='mean')
        self.anomaly_method = anomaly_method
        self.cluster_method = cluster_method
        logging.info("AutoEDA Initialized")
    
    def basic_info(self, show_info=True, show_head=True, show_stats=True, show_missing=True):
        logging.info("Displaying basic dataset information")
        if show_info:
            print("Dataset Info:")
            self.dataset.info()
        if show_head:
            print("\nFirst 5 Rows:")
            display(self.dataset.head())
        if show_stats:
            print("\nDescriptive Statistics:")
            display(self.dataset.describe(include='all'))
        if show_missing:
            print("\nMissing Values:")
            display(self.dataset.isnull().sum())
    
    def clean_data(self, remove_duplicates=True, drop_empty_cols=True, drop_empty_rows=True):
        if remove_duplicates:
            self.dataset.drop_duplicates(inplace=True)
        if drop_empty_cols:
            self.dataset.dropna(axis=1, how='all', inplace=True)
        if drop_empty_rows:
            self.dataset.dropna(axis=0, how='all', inplace=True)
        logging.info("Data cleaned based on user preferences.")
    
    def correlation_analysis(self, threshold=0.5, figsize=None):
        figsize = figsize if figsize else (12, 8)
        plt.figure(figsize=figsize)
        corr_matrix = self.dataset.corr(numeric_only=True)
        mask = np.abs(corr_matrix) >= threshold
        sns.heatmap(corr_matrix[mask], annot=True, cmap='coolwarm', fmt=".2f")
        plt.title("Feature Correlation Heatmap (Filtered by Threshold)")
        plt.show()
    
    def feature_distributions(self, bins=30, figsize=None):
        figsize = figsize if figsize else (15, 10)
        self.dataset.hist(figsize=figsize, bins=bins)
        plt.show()
    
    def outlier_analysis(self, method=None, figsize=None):
        method = method if method else 'iqr'
        figsize = figsize if figsize else (8, 4)
        for col in self.numeric_cols:
            plt.figure(figsize=figsize)
            sns.boxplot(x=self.dataset[col])
            plt.title(f"Outlier Analysis: {col}")
            plt.show()
        if method == 'iqr':
            Q1 = self.dataset[self.numeric_cols].quantile(0.25)
            Q3 = self.dataset[self.numeric_cols].quantile(0.75)
            IQR = Q3 - Q1
            self.dataset = self.dataset[~((self.dataset[self.numeric_cols] < (Q1 - 1.5 * IQR)) | (self.dataset[self.numeric_cols] > (Q3 + 1.5 * IQR))).any(axis=1)]
        elif method == 'zscore':
            self.dataset = self.dataset[(np.abs(zscore(self.dataset[self.numeric_cols])) < 3).all(axis=1)]
        elif method == 'isolation_forest':
            iso = IsolationForest(contamination=0.05)
            preds = iso.fit_predict(self.dataset[self.numeric_cols])
            self.dataset = self.dataset[preds == 1]
    
    def missing_value_handling(self, strategy=None):
        strategy = strategy if strategy else 'mean'
        imputers = {'mean': SimpleImputer(strategy='mean'),
                    'median': SimpleImputer(strategy='median'),
                    'mode': SimpleImputer(strategy='most_frequent'),
                    'knn': KNNImputer(n_neighbors=5)}
        self.dataset[self.numeric_cols] = imputers.get(strategy, imputers['mean']).fit_transform(self.dataset[self.numeric_cols])
    
    def anomaly_detection(self, method=None, contamination=0.05, eps=1.5, min_samples=5):
        method = method if method else self.anomaly_method
        contamination = contamination if contamination else 0.05
        eps = eps if eps else 1.5
        min_samples = min_samples if min_samples else 5
        
        if method == 'isolation_forest':
            iso = IsolationForest(contamination=contamination)
            self.dataset['Anomaly'] = iso.fit_predict(self.dataset[self.numeric_cols])
        elif method == 'dbscan':
            db = DBSCAN(eps=eps, min_samples=min_samples).fit(self.dataset[self.numeric_cols])
            self.dataset['Anomaly'] = db.labels_
        
        return self.dataset[self.dataset['Anomaly'] == -1]

    
    def clustering_insights(self, method=None, n_clusters=3):
        method = method if method else self.cluster_method
        model = KMeans(n_clusters=n_clusters, random_state=42) if method == 'kmeans' else DBSCAN(eps=1.5, min_samples=5)
        self.dataset['Cluster'] = model.fit_predict(self.dataset[self.numeric_cols].fillna(0))
        return self.dataset[['Cluster']]
    
    def generate_report(self, filename='eda_report.pdf'):
        pdf = FPDF()
        pdf.set_auto_page_break(auto=True, margin=15)
        pdf.add_page()
        pdf.set_font("Arial", style='B', size=16)
        pdf.cell(200, 10, "Exploratory Data Analysis Report", ln=True, align='C')
        pdf.set_font("Arial", size=12)
        pdf.multi_cell(0, 10, f"Dataset Shape: {self.dataset.shape}\n")
        pdf.multi_cell(0, 10, f"Missing Values:\n{self.dataset.isnull().sum().to_string()}\n")
        pdf.output(filename)
        logging.info(f"Report saved as {filename}")
    
    def interactive_dashboard(self):
        app = dash.Dash(__name__)
        app.layout = html.Div([
            html.H1("Interactive EDA Dashboard"),
            dcc.Graph(id='correlation-heatmap'),
            dcc.Graph(id='feature-distributions')
        ])
        
        @app.callback(
            Output('correlation-heatmap', 'figure'),
            Input('correlation-heatmap', 'id')
        )
        def update_heatmap(_):
            fig = px.imshow(self.dataset.corr(numeric_only=True), text_auto=True, color_continuous_scale='Viridis')
            return fig
        
        @app.callback(
            Output('feature-distributions', 'figure'),
            Input('feature-distributions', 'id')
        )
        def update_histogram(_):
            fig = px.histogram(self.dataset, x=self.numeric_cols[0])
            return fig
        
        app.run_server(debug=True, use_reloader=False)
