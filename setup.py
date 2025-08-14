"""
Setup script for Pike Island
"""

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

with open("requirements.txt", "r", encoding="utf-8") as fh:
    requirements = [line.strip() for line in fh if line.strip() and not line.startswith("#")]

setup(
    name="pike-island",
    version="0.1.0",
    author="Pike Island Development Team",
    author_email="dev@pikeisland.com",
    description="Data integration and normalization platform for IT asset management",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/your-org/pike-island",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: System Administrators",
        "Topic :: System :: Systems Administration",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
    ],
    python_requires=">=3.9",
    install_requires=requirements,
    extras_require={
        "dev": [
            "pytest>=7.0",
            "pytest-cov>=4.0",
            "black>=23.0",
            "flake8>=6.0",
            "mypy>=1.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "pike-island=app:main",
        ],
    },
    include_package_data=True,
    package_data={
        "pike_island": [
            "config/*.py",
            "templates/*.html",
            "static/*",
        ],
    },
)