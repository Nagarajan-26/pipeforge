import pytest
from pydantic import ValidationError

from pipeforge.models import (
    DependencyPolicy,
    DependencyRelationship,
    NodeType,
    PipelineEdge,
    PipelineNode,
)


def make_node(**overrides):
    values = {
        "node_id": "orders_mart",
        "name": "Orders Mart",
        "node_type": NodeType.DATASET,
        "system": "DATA_WAREHOUSE",
    }
    values.update(overrides)
    return PipelineNode(**values)


def test_pipeline_node_defaults_to_all_required():
    node = make_node()

    assert node.dependency_policy == DependencyPolicy.ALL_REQUIRED


def test_pipeline_node_can_use_any_available_policy():
    node = make_node(dependency_policy=DependencyPolicy.ANY_AVAILABLE)

    assert node.dependency_policy == DependencyPolicy.ANY_AVAILABLE


def test_pipeline_edge_defaults_to_depends_on():
    edge = PipelineEdge(
        source_node_id="source_a",
        target_node_id="transform_a",
    )

    assert edge.relationship == DependencyRelationship.DEPENDS_ON


def test_pipeline_edge_rejects_unsupported_relationship():
    with pytest.raises(ValidationError):
        PipelineEdge(
            source_node_id="source_a",
            target_node_id="transform_a",
            relationship="feeds_into",
        )


def test_pipeline_node_rejects_unknown_dependency_policy():
    with pytest.raises(ValidationError):
        make_node(dependency_policy="best_effort")
