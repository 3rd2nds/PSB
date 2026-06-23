from setuptools import setup, find_packages

setup(
    name='psb',
    version='0.1.0',
    description='Personal Second Brain — your personal data substrate',
    author='PSB Contributors',
    packages=find_packages(),
    python_requires='>=3.9',
    install_requires=[
        'click>=8.0',
        'pydantic>=2.0',
    ],
    extras_require={
        'api': ['fastapi>=0.100', 'uvicorn>=0.24'],
        'dev': ['pytest>=7.0', 'pytest-cov>=4.0'],
    },
    entry_points={
        'console_scripts': [
            'psb=psb.cli:cli',
        ],
    },
    include_package_data=True,
)
