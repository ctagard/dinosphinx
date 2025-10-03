"""
Pipeline management for data processing.

This module provides classes for building and executing processing pipelines
with support for stages, error handling, and async operations.
"""

from typing import List, Any, Optional, Callable
from dataclasses import dataclass, field
from enum import Enum
import asyncio


class PipelineStatus(Enum):
    """Status of a pipeline execution."""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class PipelineStage:
    """
    Represents a single stage in a processing pipeline.

    Attributes:
        name: Stage name
        processor: The processing function
        enabled: Whether this stage is active
        retry_count: Number of retries on failure
    """

    name: str
    processor: Callable[[Any], Any]
    enabled: bool = True
    retry_count: int = 0


class Pipeline:
    """
    A data processing pipeline.

    Orchestrates multiple processing stages in sequence, with support
    for error handling, retries, and monitoring.

    Args:
        name: Pipeline name
        stages: List of pipeline stages

    Example:
        >>> def stage1(data):
        ...     return data * 2
        >>> def stage2(data):
        ...     return data + 1
        >>> pipeline = Pipeline("math", [
        ...     PipelineStage("multiply", stage1),
        ...     PipelineStage("add", stage2)
        ... ])
        >>> pipeline.execute(5)
        11
    """

    def __init__(self, name: str, stages: Optional[List[PipelineStage]] = None):
        self.name = name
        self.stages = stages or []
        self.status = PipelineStatus.PENDING
        self._results_cache: List[Any] = []

    def add_stage(self, stage: PipelineStage) -> None:
        """
        Add a stage to the pipeline.

        Args:
            stage: The stage to add
        """
        self.stages.append(stage)

    def remove_stage(self, name: str) -> bool:
        """
        Remove a stage by name.

        Args:
            name: Name of the stage to remove

        Returns:
            True if stage was removed, False if not found
        """
        for i, stage in enumerate(self.stages):
            if stage.name == name:
                self.stages.pop(i)
                return True
        return False

    def execute(self, data: Any) -> Any:
        """
        Execute the pipeline on data.

        Runs all enabled stages in sequence, passing the output
        of each stage to the next.

        Args:
            data: Input data to process

        Returns:
            The final processed data

        Raises:
            RuntimeError: If pipeline execution fails
        """
        self.status = PipelineStatus.RUNNING
        result = data

        try:
            for stage in self.stages:
                if not stage.enabled:
                    continue

                result = self._execute_stage(stage, result)

            self.status = PipelineStatus.COMPLETED
            self._results_cache.append(result)
            return result

        except Exception as e:
            self.status = PipelineStatus.FAILED
            raise RuntimeError(f"Pipeline '{self.name}' failed: {e}") from e

    def _execute_stage(self, stage: PipelineStage, data: Any) -> Any:
        """
        Execute a single stage with retry logic.

        Args:
            stage: The stage to execute
            data: Input data

        Returns:
            Processed data
        """
        attempts = 0
        max_attempts = stage.retry_count + 1

        while attempts < max_attempts:
            try:
                return stage.processor(data)
            except Exception as e:
                attempts += 1
                if attempts >= max_attempts:
                    raise
                # Continue to retry

    async def execute_async(self, data: Any) -> Any:
        """
        Execute the pipeline asynchronously.

        Args:
            data: Input data to process

        Returns:
            The final processed data
        """
        self.status = PipelineStatus.RUNNING
        result = data

        try:
            for stage in self.stages:
                if not stage.enabled:
                    continue

                # Run in executor for non-async processors
                result = await asyncio.get_event_loop().run_in_executor(
                    None, stage.processor, result
                )

            self.status = PipelineStatus.COMPLETED
            return result

        except Exception as e:
            self.status = PipelineStatus.FAILED
            raise RuntimeError(f"Pipeline '{self.name}' failed: {e}") from e

    def get_stage_names(self) -> List[str]:
        """
        Get names of all stages.

        Returns:
            List of stage names
        """
        return [stage.name for stage in self.stages]

    def clear_cache(self) -> None:
        """Clear the results cache."""
        self._results_cache.clear()

    @property
    def is_running(self) -> bool:
        """Check if pipeline is currently running."""
        return self.status == PipelineStatus.RUNNING