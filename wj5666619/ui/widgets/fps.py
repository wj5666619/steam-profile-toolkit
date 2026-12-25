"""Shared frame-rate slider and presets for GIF exports."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QSlider


def add_fps_controls(layout, title):
    slider = QSlider(Qt.Horizontal)
    slider.setAccessibleName(title)
    slider.setRange(5, 60)
    slider.setValue(24)

    header = QHBoxLayout()
    header.addWidget(QLabel(title))
    header.addStretch()
    value = QLabel(f"{slider.value()} fps")
    header.addWidget(value)
    slider.valueChanged.connect(lambda fps: value.setText(f"{fps} fps"))
    layout.addLayout(header)
    layout.addWidget(slider)

    presets = QHBoxLayout()
    presets.setSpacing(4)
    for label, fps in (("默认", 24), ("流畅", 15), ("节省", 10), ("PPT", 5)):
        button = QPushButton(label)
        button.setToolTip(f"{fps} fps")
        button.clicked.connect(lambda checked=False, rate=fps: slider.setValue(rate))
        presets.addWidget(button)
    layout.addLayout(presets)
    return slider
