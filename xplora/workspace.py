"""Common entry point for the Xplora data workflow."""
from ._frame import check_frame
from .quality import validate
from .clean import clean
from .compare import compare_datasets
from .features import inspect_features
from .visuals import missingness_chart
from .preprocessing import NumericPreprocessor
from .mixed import MixedPreprocessor


class Xplora:
    def __init__(self, data, *, target=None, task=None):
        check_frame(data)
        if target is not None and target not in data:
            raise ValueError("Target column not found")
        if task not in (None, "classification", "regression", "forecasting", "exploration"):
            raise ValueError("Unknown task")
        self._data = data.copy(deep=True)
        self.target = target
        self.task = task

    @property
    def data(self):
        return self._data.copy(deep=True)

    def eda(self, **options):
        try:
            from xplora_eda import analyse
        except ModuleNotFoundError as exc:
            if exc.name != "xplora_eda":
                raise
            raise ImportError("Install Xplora-Automated-EDA before calling eda()") from exc
        options.setdefault("target", self.target)
        options.setdefault("task", self.task)
        return analyse(self._data, **options)

    def quality(self, rules, **options):
        return validate(self._data, rules, **options)

    def clean(self, **options):
        return clean(self._data, **options)

    def fit_numeric(self, **options):
        if self.target is not None:
            if options.get('target', self.target) != self.target:
                raise ValueError('Cannot override workspace target during preprocessing')
            options['target'] = self.target
        return NumericPreprocessor.fit(self._data, **options)

    def fit_mixed(self, **options):
        if self.target is not None:
            if options.get('target', self.target) != self.target:
                raise ValueError('Cannot override workspace target during preprocessing')
            options['target'] = self.target
        return MixedPreprocessor.fit(self._data, **options)

    def compare(self, current, **options):
        return compare_datasets(self._data, current, **options)

    def features(self, **options):
        options.setdefault('target', self.target)
        return inspect_features(self._data, **options)

    def visualise(self, path=None, **options):
        return missingness_chart(self._data, path, **options)

    def report(self, path, **options):
        return self.eda(**options).to_html(path)
