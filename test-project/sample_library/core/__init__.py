"""
Core functionality for the sample library.

This module provides the main processing classes and pipeline management.
"""

from .processor import DataProcessor
from .pipeline import Pipeline, PipelineStage

__all__ = ["DataProcessor", "Pipeline", "PipelineStage"]