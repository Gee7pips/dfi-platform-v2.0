"""
DFI Platform v2.0 - Setup Configuration
Production-ready AI platform for African Development Finance Institutions
"""

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

with open("requirements.txt", "r", encoding="utf-8") as fh:
    requirements = [line.strip() for line in fh if line.strip() and not line.startswith("#")]

setup(
    name="dfi-platform",
    version="2.0.0",
    author="Africa DFI Digital Consortium",
    author_email="tech@dfi-consortium.africa",
    description="AI-powered risk & compliance platform for African DFIs",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/africa-dfi/dfi-platform-v2.0",
    project_urls={
        "Documentation": "https://docs.dfi-consortium.africa",
        "Bug Tracker": "https://github.com/africa-dfi/dfi-platform-v2.0/issues",
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Financial and Insurance Industry",
        "Topic :: Office/Business :: Financial",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Operating System :: OS Independent",
    ],
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    python_requires=">=3.10",
    install_requires=requirements,
    extras_require={
        "dev": [
            "jupyter>=1.0.0",
            "ipython>=8.16.0",
            "notebook>=7.0.0",
        ],
        "docs": [
            "sphinx>=7.2.0",
            "sphinx-rtd-theme>=1.3.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "dfi-api=api.main:main",
            "dfi-train=models.train:main",
            "dfi-ingest=pipelines.ingestion.main:main",
            "dfi-migrate=scripts.migration.migrate:main",
        ],
    },
    include_package_data=True,
    zip_safe=False,
)
