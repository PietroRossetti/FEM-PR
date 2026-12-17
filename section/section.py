from __future__ import annotations
from abc import ABC, abstractmethod
from numpy import ndarray


class Section(ABC):
    def __init__(self, id: str | int):
        self.id = id
        #self.sectionState = SectionState()
        
    # -----------------------------------------------------
    #       SECTION STATE DETERMINATION - start
    # -----------------------------------------------------
    @abstractmethod
    def setSectionDeformations(self, e: ndarray) -> None:
        '''
        e: section deformations {eps, curvature}^t
        '''
        ...

    @abstractmethod
    def getSectionForces(self) -> ndarray:
        ...

    @abstractmethod
    def getSectionStiffness(self) -> ndarray:
        ...
    # -----------------------------------------------------
    #       SECTION STATE DETERMINATION - end
    # -----------------------------------------------------

    # ----------------------------------------------------------------------------------------------
    #           State Management
    #           called by Element
    # ----------------------------------------------------------------------------------------------
    @abstractmethod
    def commit(self) -> None:
        '''store the trial state as converged state (after a converged step)'''
        ...

    @abstractmethod
    def revert(self) -> None:
        '''restore the last converged state (after a diverged step)'''
        ...

    @abstractmethod
    def getCopy(self):
        ...