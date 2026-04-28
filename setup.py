"""Setup script for Smart Budget and Expense Advisor."""

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="smart-budget-advisor",
    version="0.1.0",
    author="Smart Budget Team",
    description="AI-powered personal finance management system",
    long_description=long_description,
    long_description_content_type="text/markdown",
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    python_requires=">=3.9",
    install_requires=[
        "pydantic>=2.0.0",
        "hypothesis>=6.0.0",
        "crewai>=0.1.0",
        "python-dateutil>=2.8.0",
        "pytest>=7.0.0",
        "pytest-asyncio>=0.21.0",
        "structlog>=23.0.0",
    ],
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Developers",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
    ],
    entry_points={
        "console_scripts": [
            "smart-budget-advisor=src.cli:cli_entry_point",
        ],
    },
)
