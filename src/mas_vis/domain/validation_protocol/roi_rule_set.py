from __future__ import annotations

from collections.abc import Sequence

from mas_vis.domain.common import Identifier
from mas_vis.domain.validation_protocol.check_rule import CheckRule
from mas_vis.domain.validation_protocol.filter_instance import FilterInstance
from mas_vis.domain.validation_protocol.image_source import ImageSource


class ROIRuleSet:
    __slots__ = ("_roi_id", "_image_source", "_pipeline", "_rules")

    def __init__(
        self,
        roi_id: Identifier,
        image_source: ImageSource,
        pipeline: Sequence[FilterInstance] | None = None,
        rules: Sequence[CheckRule] | None = None,
    ) -> None:
        self._roi_id = roi_id
        self._image_source = self._validate_image_source(image_source)
        self._pipeline = self._validate_pipeline(pipeline)
        self._rules = self._validate_rules(rules)

    @property
    def roi_id(self) -> Identifier:
        return self._roi_id

    @property
    def image_source(self) -> ImageSource:
        return self._image_source

    @property
    def pipeline(self) -> tuple[FilterInstance, ...]:
        return tuple(self._pipeline)

    @property
    def rules(self) -> tuple[CheckRule, ...]:
        return tuple(self._rules)

    @staticmethod
    def _validate_image_source(image_source: ImageSource) -> ImageSource:
        if not isinstance(image_source, ImageSource):
            raise ValueError("image_source must be an ImageSource")

        return image_source

    @staticmethod
    def _validate_pipeline(
        pipeline: Sequence[FilterInstance] | None,
    ) -> list[FilterInstance]:
        if pipeline is None:
            return []

        if isinstance(pipeline, (str, bytes)):
            raise ValueError("pipeline must be a sequence of FilterInstance")

        result = list(pipeline)

        if not all(isinstance(item, FilterInstance) for item in result):
            raise ValueError("all pipeline items must be FilterInstance instances")

        instance_ids = [item.instance_id for item in result]
        if len(instance_ids) != len(set(instance_ids)):
            raise ValueError("filter instance IDs must be unique")

        return result

    @staticmethod
    def _validate_rules(
        rules: Sequence[CheckRule] | None,
    ) -> list[CheckRule]:
        if rules is None:
            return []

        if isinstance(rules, (str, bytes)):
            raise ValueError("rules must be a sequence of CheckRule")

        result = list(rules)

        if not all(isinstance(item, CheckRule) for item in result):
            raise ValueError("all rules must be CheckRule instances")

        rule_ids = [item.rule_id for item in result]
        if len(rule_ids) != len(set(rule_ids)):
            raise ValueError("rule IDs must be unique")

        return result

    def add_filter(self, filter_instance: FilterInstance) -> None:
        if not isinstance(filter_instance, FilterInstance):
            raise ValueError("filter_instance must be a FilterInstance")

        if any(
            item.instance_id == filter_instance.instance_id
            for item in self._pipeline
        ):
            raise ValueError("filter instance ID already exists")

        self._pipeline.append(filter_instance)

    def remove_filter(self, instance_id: Identifier) -> FilterInstance:
        for index, item in enumerate(self._pipeline):
            if item.instance_id == instance_id:
                return self._pipeline.pop(index)

        raise ValueError("filter instance not found")

    def get_filter(self, instance_id: Identifier) -> FilterInstance:
        for item in self._pipeline:
            if item.instance_id == instance_id:
                return item

        raise ValueError("filter instance not found")

    def add_rule(self, rule: CheckRule) -> None:
        if not isinstance(rule, CheckRule):
            raise ValueError("rule must be a CheckRule")

        if any(item.rule_id == rule.rule_id for item in self._rules):
            raise ValueError("rule ID already exists")

        self._rules.append(rule)

    def remove_rule(self, rule_id: Identifier) -> CheckRule:
        for index, item in enumerate(self._rules):
            if item.rule_id == rule_id:
                return self._rules.pop(index)

        raise ValueError("rule not found")

    def get_rule(self, rule_id: Identifier) -> CheckRule:
        for item in self._rules:
            if item.rule_id == rule_id:
                return item

        raise ValueError("rule not found")