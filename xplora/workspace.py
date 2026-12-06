"""Common entry point for the Xplora data workflow."""
from ._frame import check_frame
from .quality import validate
from .clean import clean
from .compare import compare_datasets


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
        return analyse(self._data, **options)

    def quality(self, rules, **options):
        return validate(self._data, rules, **options)

    def clean(self, **options):
        return clean(self._data, **options)

    def compare(self, current):
        return compare_datasets(self._data, current)

    def report(self, path, **options):
        return self.eda(**options).to_html(path)
