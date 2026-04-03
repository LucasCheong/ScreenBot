from setuptools import setup, find_packages

setup(
    name="screenbot",
    version="1.0.0",
    packages=find_packages(),
    python_requires=">=3.8",
    install_requires=[
        "ultralytics>=8.0.0",
        "mss>=9.0.0",
        "pyautogui>=0.9.54",
        "pynput>=1.7.6",
        "opencv-python>=4.8.0",
        "numpy>=1.24.0",
        "PyYAML>=6.0",
        "Pillow>=10.0.0",
        "scikit-image>=0.21.0",
        "colorama>=0.4.6",
    ],
    entry_points={
        "console_scripts": [
            "screenbot=screenbot.cli:main",
        ],
    },
)
