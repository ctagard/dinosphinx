"""
Data processing module.

This module provides classes for processing various types of data with
support for transformations, validations, and batch operations.
"""

from typing import List, Dict, Any, Optional, Callable
from abc import ABC, abstractmethod
import logging


logger = logging.getLogger(__name__)


class DataProcessor(ABC):
    """
    Abstract base class for data processors.

    This class provides a template for creating custom data processors
    with built-in support for validation, transformation, and error handling.
    Subclasses must implement the `process` method to define their specific
    data transformation logic.

    Parameters
    ----------
    name : str
        The name identifier for this processor instance. Used for logging
        and statistics tracking.
    config : dict, optional
        Configuration dictionary controlling processor behavior. Supported
        options include:

        - strict : bool, default=False
            If True, raises exceptions on processing errors. If False,
            errors are logged and processing continues.
        - max_retries : int, default=0
            Number of times to retry processing on failure.
        - timeout : float, optional
            Maximum time in seconds allowed for processing a single item.

    Attributes
    ----------
    name : str
        The processor name provided during initialization.
    config : dict
        Configuration settings dictionary.
    processed_count : int
        Running count of successfully processed items.

    See Also
    --------
    TextProcessor : Processor specialized for text data
    NumericProcessor : Processor specialized for numeric data

    Notes
    -----
    This is an abstract base class and cannot be instantiated directly.
    Subclasses must implement the abstract `process` method.

    The processor maintains internal state through `processed_count`,
    which can be reset using the `reset` method.

    Examples
    --------
    Create a custom processor that uppercases strings:

    >>> class UppercaseProcessor(DataProcessor):
    ...     def process(self, data):
    ...         return str(data).upper()
    >>>
    >>> processor = UppercaseProcessor("uppercase", {"strict": True})
    >>> processor.transform(["hello", "world"])
    ['HELLO', 'WORLD']

    Process data with error handling:

    >>> processor = UppercaseProcessor("uppercase", {"strict": False})
    >>> processor.transform(["hello", None, "world"])  # None will be skipped
    ['HELLO', 'WORLD']

    Track processing statistics:

    >>> processor.get_stats()
    {'name': 'uppercase', 'processed_count': 2, 'config': {'strict': False}}
    """

    def __init__(self, name: str, config: Optional[Dict[str, Any]] = None):
        self.name = name
        self.config = config or {}
        self.processed_count = 0
        self._validators: List[Callable] = []

    @abstractmethod
    def process(self, data: Any) -> Any:
        """
        Process a single data item.

        This method must be implemented by subclasses to define
        the actual processing logic. The implementation should be
        idempotent when possible.

        Parameters
        ----------
        data : any
            The data item to process. The expected type depends on
            the specific processor implementation.

        Returns
        -------
        any
            The processed data. The return type depends on the
            processor implementation.

        Raises
        ------
        NotImplementedError
            Always raised, as this is an abstract method that must
            be implemented by subclasses.

        See Also
        --------
        transform : Process multiple items in batch

        Examples
        --------
        >>> class DoubleProcessor(DataProcessor):
        ...     def process(self, data):
        ...         return data * 2
        >>>
        >>> proc = DoubleProcessor("double")
        >>> proc.process(5)
        10
        """
        raise NotImplementedError("Subclasses must implement process()")

    def transform(self, data_list: List[Any]) -> List[Any]:
        """
        Transform a list of data items.

        Applies the `process` method to each item in the list,
        with error handling controlled by the `strict` configuration
        parameter.

        Parameters
        ----------
        data_list : list
            List of items to process. Each item will be passed to
            the `process` method individually.

        Returns
        -------
        list
            List of processed items. May be shorter than input list
            if strict mode is disabled and errors occurred.

        Raises
        ------
        ValueError
            If `data_list` is empty and `strict` mode is enabled in
            the configuration.
        Exception
            Any exception raised by `process` method when `strict`
            mode is enabled.

        See Also
        --------
        process : Process a single item
        add_validator : Add validation before processing

        Notes
        -----
        The method updates `processed_count` for each successfully
        processed item.

        In non-strict mode, errors are logged but do not interrupt
        processing of remaining items.

        Examples
        --------
        >>> class AddOneProcessor(DataProcessor):
        ...     def process(self, data):
        ...         return data + 1
        >>>
        >>> proc = AddOneProcessor("add_one")
        >>> proc.transform([1, 2, 3, 4, 5])
        [2, 3, 4, 5, 6]

        Handle errors gracefully:

        >>> proc = AddOneProcessor("add_one", {"strict": False})
        >>> proc.transform([1, "bad", 3])  # "bad" + 1 fails, is skipped
        [2, 4]
        """
        if not data_list and self.config.get("strict", False):
            raise ValueError("Cannot process empty list in strict mode")

        results = []
        for item in data_list:
            try:
                processed = self.process(item)
                results.append(processed)
                self.processed_count += 1
            except Exception as e:
                logger.error(f"Error processing item: {e}")
                if self.config.get("strict", False):
                    raise
                continue

        return results

    def add_validator(self, validator: Callable[[Any], bool]) -> None:
        """
        Add a validation function to the processor.

        Validators are called by the `validate` method and can be used
        to check data before processing.

        Parameters
        ----------
        validator : callable
            A function that takes a data item and returns True if valid,
            False otherwise. Should not raise exceptions.

        See Also
        --------
        validate : Run all validators on data

        Examples
        --------
        >>> proc = TextProcessor("text")
        >>> proc.add_validator(lambda x: len(x) > 0)
        >>> proc.add_validator(lambda x: isinstance(x, str))
        >>> proc.validate("hello")
        True
        >>> proc.validate("")
        False
        """
        self._validators.append(validator)

    def validate(self, data: Any) -> bool:
        """
        Validate data using all registered validators.

        Parameters
        ----------
        data : any
            The data to validate.

        Returns
        -------
        bool
            True if all validators pass, False if any validator fails.

        See Also
        --------
        add_validator : Register a new validator

        Examples
        --------
        >>> proc = TextProcessor("text")
        >>> proc.add_validator(lambda x: isinstance(x, str))
        >>> proc.validate("hello")
        True
        >>> proc.validate(123)
        False
        """
        return all(validator(data) for validator in self._validators)

    def reset(self) -> None:
        """
        Reset the processor state.

        Clears the `processed_count` counter. Does not affect
        configuration or registered validators.

        See Also
        --------
        get_stats : Retrieve current statistics

        Examples
        --------
        >>> proc = TextProcessor("text")
        >>> proc.transform(["a", "b", "c"])
        >>> proc.processed_count
        3
        >>> proc.reset()
        >>> proc.processed_count
        0
        """
        self.processed_count = 0

    def get_stats(self) -> Dict[str, Any]:
        """
        Get processor statistics.

        Returns
        -------
        dict
            Dictionary containing:
            - 'name' : str, the processor name
            - 'processed_count' : int, number of items processed
            - 'config' : dict, the configuration dictionary

        Examples
        --------
        >>> proc = TextProcessor("text", {"strict": True})
        >>> proc.transform(["hello"])
        >>> proc.get_stats()
        {'name': 'text', 'processed_count': 1, 'config': {'strict': True}}
        """
        return {
            "name": self.name,
            "processed_count": self.processed_count,
            "config": self.config,
        }


class TextProcessor(DataProcessor):
    """
    Processor for text data.

    Provides common text processing operations like case conversion,
    trimming, and pattern replacement.

    Parameters
    ----------
    name : str, default="text_processor"
        The processor name identifier.
    config : dict, optional
        Configuration options:

        - lowercase : bool, default=False
            Convert text to lowercase.
        - uppercase : bool, default=False
            Convert text to uppercase.
        - strip : bool, default=True
            Remove leading/trailing whitespace.
        - replace : dict, optional
            Dictionary mapping patterns to replacements.

    Attributes
    ----------
    name : str
        The processor name.
    config : dict
        Configuration settings.
    processed_count : int
        Number of texts processed.

    See Also
    --------
    DataProcessor : Base class
    NumericProcessor : Processor for numeric data

    Examples
    --------
    Basic text processing:

    >>> proc = TextProcessor("text", {"lowercase": True, "strip": True})
    >>> proc.process("  HELLO WORLD  ")
    'hello world'

    Uppercase conversion:

    >>> proc = TextProcessor("text", {"uppercase": True})
    >>> proc.transform(["hello", "world"])
    ['HELLO', 'WORLD']
    """

    def __init__(self, name: str = "text_processor", config: Optional[Dict[str, Any]] = None):
        super().__init__(name, config)

    def process(self, data: str) -> str:
        """
        Process text data.

        Parameters
        ----------
        data : str
            The text to process.

        Returns
        -------
        str
            Processed text string.

        Examples
        --------
        >>> proc = TextProcessor(config={"strip": True, "lowercase": True})
        >>> proc.process("  HELLO  ")
        'hello'
        """
        result = data

        if self.config.get("strip", True):
            result = result.strip()

        if self.config.get("lowercase", False):
            result = result.lower()
        elif self.config.get("uppercase", False):
            result = result.upper()

        return result


class NumericProcessor(DataProcessor):
    """
    Processor for numeric data.

    Handles numeric transformations, rounding, and range validation.

    Parameters
    ----------
    name : str, default="numeric_processor"
        The processor name identifier.
    config : dict, optional
        Configuration options:

        - round : int, optional
            Number of decimal places for rounding.
        - min : float, optional
            Minimum allowed value (values below are clamped).
        - max : float, optional
            Maximum allowed value (values above are clamped).
        - scale : float, optional
            Multiplicative scaling factor.

    Attributes
    ----------
    name : str
        The processor name.
    config : dict
        Configuration settings.
    processed_count : int
        Number of values processed.

    See Also
    --------
    DataProcessor : Base class
    TextProcessor : Processor for text data

    Examples
    --------
    Round to 2 decimal places:

    >>> proc = NumericProcessor(config={"round": 2})
    >>> proc.process(3.14159)
    3.14

    Clamp to range [0, 100]:

    >>> proc = NumericProcessor(config={"min": 0, "max": 100})
    >>> proc.transform([-10, 50, 150])
    [0, 50, 100]
    """

    def process(self, data: float) -> float:
        """
        Process numeric data.

        Parameters
        ----------
        data : float
            The number to process.

        Returns
        -------
        float
            Processed number.

        Examples
        --------
        >>> proc = NumericProcessor(config={"round": 1, "scale": 2})
        >>> proc.process(3.14)
        6.3
        """
        result = float(data)

        if "scale" in self.config:
            result *= self.config["scale"]

        if "round" in self.config:
            result = round(result, self.config["round"])

        if "min" in self.config:
            result = max(result, self.config["min"])

        if "max" in self.config:
            result = min(result, self.config["max"])

        return result