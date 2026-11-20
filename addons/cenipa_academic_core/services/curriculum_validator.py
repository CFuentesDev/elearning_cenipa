# -*- coding: utf-8 -*-
"""Servicios puros de validación curricular desacoplados del ORM de Odoo."""

from dataclasses import dataclass
from typing import Dict, Iterable, List, Set, Tuple


@dataclass(frozen=True)
class CurriculumNode:
    """Representación ligera de una línea de pensum para validación de grafos."""

    node_id: int
    label: str
    term_number: int
    prerequisite_ids: Tuple[int, ...] = ()
    corequisite_ids: Tuple[int, ...] = ()


def validate_curriculum_graph(nodes: Iterable[CurriculumNode]) -> None:
    """Detecta auto-prelaciones, referencias externas y ciclos en el grafo curricular.

    Lanza ValueError si el grafo no es un DAG válido para prerrequisitos/correquisitos.
    """
    node_map: Dict[int, CurriculumNode] = {n.node_id: n for n in nodes}
    adjacency: Dict[int, List[int]] = {}

    for node_id, node in node_map.items():
        deps = list(node.prerequisite_ids) + list(node.corequisite_ids)
        for dep_id in deps:
            if dep_id == node_id:
                raise ValueError(f"La materia '{node.label}' no puede ser prelación de sí misma.")
            if dep_id not in node_map:
                raise ValueError(
                    f"La prelación (ID {dep_id}) de '{node.label}' no pertenece al mismo plan de estudios."
                )
        adjacency[node_id] = deps

    # 0 = no visitado, 1 = en pila activa, 2 = completado
    state: Dict[int, int] = {node_id: 0 for node_id in node_map}

    def dfs(current: int, trail: List[str]) -> None:
        state[current] = 1
        current_label = node_map[current].label
        for nxt in adjacency[current]:
            if state[nxt] == 1:
                cycle = " -> ".join([*trail, current_label, node_map[nxt].label])
                raise ValueError(f"Se detectó un ciclo de prelaciones: {cycle}.")
            if state[nxt] == 0:
                dfs(nxt, [*trail, current_label])
        state[current] = 2

    for node_id in node_map:
        if state[node_id] == 0:
            dfs(node_id, [])


def validate_term_ordering(nodes: Iterable[CurriculumNode]) -> None:
    """Valida coherencia temporal de tramos/semestres entre materias y sus prelaciones."""
    node_map: Dict[int, CurriculumNode] = {n.node_id: n for n in nodes}

    for node in node_map.values():
        for prereq_id in node.prerequisite_ids:
            prereq = node_map.get(prereq_id)
            if prereq and prereq.term_number >= node.term_number:
                raise ValueError(
                    f"El prerrequisito '{prereq.label}' (tramo {prereq.term_number}) debe estar "
                    f"en un tramo anterior a '{node.label}' (tramo {node.term_number})."
                )
        for coreq_id in node.corequisite_ids:
            coreq = node_map.get(coreq_id)
            if coreq and coreq.term_number > node.term_number:
                raise ValueError(
                    f"El correquisito '{coreq.label}' (tramo {coreq.term_number}) no puede ubicarse "
                    f"en un tramo posterior a '{node.label}' (tramo {node.term_number})."
                )


def check_subject_eligibility(
    prerequisite_ids: Iterable[int],
    corequisite_ids: Iterable[int],
    approved_subject_ids: Set[int],
    concurrent_subject_ids: Set[int],
) -> Tuple[bool, List[int], List[int]]:
    """Evalúa si un estudiante cumple prerrequisitos y correquisitos para inscribir una materia.

    Un prerrequisito debe estar aprobado.
    Un correquisito puede estar aprobado previamente o cursándose en el mismo período.
    """
    missing_prereqs = [sid for sid in prerequisite_ids if sid not in approved_subject_ids]
    satisfied_for_coreq = approved_subject_ids | concurrent_subject_ids
    missing_coreqs = [sid for sid in corequisite_ids if sid not in satisfied_for_coreq]
    return (not missing_prereqs and not missing_coreqs, missing_prereqs, missing_coreqs)

