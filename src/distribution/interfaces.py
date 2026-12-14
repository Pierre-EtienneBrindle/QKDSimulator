"""Module containing all the interfaces to create custom QKD"""

from typing import List, Tuple, NoReturn, Union
from abc import abstractmethod

from src.distribution.core import System
from src.record_management import Recordable


class Environment(Recordable):
    """Abstract class/interface that represents the generic behavior of a
    noisy environment"""

    @classmethod
    @abstractmethod
    def is_eve(cls) -> bool:
        """
        Returns wether the environment represents an Eve or not

        :return: Wether the environment represents and Eavesdropper
        :rtype: bool
        """
        raise NotImplementedError(
            "This abstract class method wasn't implemented"
        )

    @abstractmethod
    def compute_eve_info(
        self,
        measurements: List[str],
        labels: List[str],
    ) -> Union[str, NoReturn]:
        """
        For environment that represents an eavesdropper's behavior, computes
        the bits measured by Eve on each attempt. Might be used to compute
        the amount of shared entropy between Eve and Alice's raw key. If the
        environment doesn't represent an eavesdropper's behavior, the output
        will always be None.

        :return: The list of each bit measured by Eve
        :rtype: List[str]"""
        raise NotImplementedError("This abstract method wasn't implemented")

    @abstractmethod
    def apply_environment_after_segment(
        self,
        segment_number: int,
        curr_system: System,
        transmitted_qubits: List[str],
    ) -> System:
        """
        Applies the environment to the system. This operation should only
        affect qubits created for this specific environment and the qubits
        transmitted in the quantum communication channel. In the case of an
        eave's dropper, it can also read any classical communication qubit

        :param segment_number: The segment of the protocol after witch the
            environment is placed (used for Eve's)
        :type segment_number: int
        :param curr_system: The system to apply the environment to
        :type curr_system: System
        :param transmitted_qubits: The labels of the qubits that are
            transmitted over the quantum communication channel
        :type transmitted_qubits: List[str]
        :return: The system after the environment was applied. This system
            might have greater dimensions than the original one.
        :rtype: System"""
        raise NotImplementedError("This abstract method wasn't implemented")


class DistributionProtocol(Recordable):
    """Abstract class/interface of all QKD protocol"""

    security: float
    correctness: float
    max_error_rate: float

    def __init__(
        self,
        security: float,
        correctness: float,
        max_error_rate: float,
    ):
        super().__init__()
        self.security = security
        self.correctness = correctness
        self.max_error_rate = max_error_rate

    @abstractmethod
    def compute_raw_keys(
        self,
        measurements: List[str],
        labels: List[str],
    ) -> Tuple[str, str, float]:
        """
        Computes the raw key that Alice and Bob would have had after doing
        each measurement.

        :param measurements: The list of all the results of the measurements
            of the system
        :type measurements: List[str]
        :param labels: The name of each qubit to be able to identify Alice's
            and Bob's qubits
        :type labels: List[str]
        :return: Alice's raw key, Bob's raw key and the error rate in this
            order.
        :rtype: Tuple[str,str,float]
        """
        raise NotImplementedError("This abstract method wasn't implemented")

    @abstractmethod
    def reset_internal_state(self) -> None:
        """
        Resets the internal state of the class as it was before any measurements where done
        """
        raise NotImplementedError("This abstract method wasn't implemented")

    @abstractmethod
    def apply_protocol_segment(
        self,
        segment_number: int,
        curr_system: System,
    ) -> Tuple[System, List[str]]:
        """
        Applies a segment of the protocol to the system. A segment always end
        when Alice and/or Bob sends qubit over the quantum channel and/or
        communicate with one another.

        :param segment_number: Part of the protocol to do. Starts with 0
        :type segment_number: int
        :param curr_system: The system before the application of the protocol
        :type curr_system: System
        :return: The new system after doing the segment of the protocol and
            the labels of the qubits that will be transmitted over the quantum
            channel at the end of the segment
        :rtype: Tuple[System, List[str]]
        """
        raise NotImplementedError("This abstract method wasn't implemented")

    @abstractmethod
    def get_num_segments(self) -> int:
        """
        Gives the number of segments of the protocol

        :return: The number of segments of the protocol
        :rtype: int"""
        raise NotImplementedError("This abstract method wasn't implemented")

    @abstractmethod
    def is_done(self, measurements: List[str], labels: List[str]) -> bool:
        """
        Checks whether the protocol was completed or not (ie. where enough
        iterations done)

        :param measurements: The measurements that were already done.
        :type measurements: List[str]
        :param labels: The name of each bit
        :type labels: List[str]
        :return: True iff the protocol is done
        :rtype: bool"""
        raise NotImplementedError("This abstract method wasn't implemented")

    @abstractmethod
    def get_max_key_length(
        self,
        error_rate: float,
        nb_bits_revealed: int,
    ) -> int:
        """
        Gets the maximal secured key length.

        :param error_rate: The error rate found after the distribution. This
            should include the statistical fluctuation if there are
            considered.
        :type error_rate: float
        :param nb_bits_revealed: The number of bits revealed while doing
            information reconciliation.
        :type nb_bits_revealed: int
        :return: The maximal secured key length to be outputted.
        """

        raise NotImplementedError("This abstract method wasn't implemented")
