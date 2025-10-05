from setuptools import setup, find_packages

setup(
    name="uav-deconfliction",
    version="1.0.0",
    description="UAV Strategic Deconfliction System for shared airspace",
    author="FlytBase Assignment 2025",
    packages=find_packages(),
    install_requires=[
        "numpy>=1.21.0",
        "matplotlib>=3.4.0",
        "pillow>=8.0.0",
    ],
    python_requires=">=3.8",
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Topic :: Scientific/Engineering",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
    ],
)