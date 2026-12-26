from PySide6.QtCore import QThread, Signal

from wj5666619.common.net import describe
from wj5666619.media.image.cutout import subject_mask


class CutoutJob(QThread):
    stage = Signal(str)
    ready = Signal(object)
    failed = Signal(str)

    def __init__(self, image, parent):
        super().__init__(parent)
        self.image = image

    def run(self):
        try:
            self.ready.emit(subject_mask(self.image, progress=self.stage.emit))
        except Exception as error:
            self.failed.emit(describe(error))
