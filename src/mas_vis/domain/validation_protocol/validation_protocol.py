
from __future__ import annotations

from collections.abc import Sequence

from mas_vis.domain.common import Identifier
from mas_vis.domain.validation_protocol.check_rule import CheckRule
from mas_vis.domain.validation_protocol.filter_instance import FilterInstance
from mas_vis.domain.validation_protocol.roi_rule_set import ROIRuleSet


class ValidationProtocol:
    __slots__ = (
        "_main_image_pipeline",
        "_main_image_rules",
        "_roi_rules",
    )

    def __init__(
        self,
        main_image_pipeline: Sequence[FilterInstance] | None = None,
        main_image_rules: Sequence[CheckRule] | None = None,
        roi_rules: Sequence[ROIRuleSet] | None = None,
    ) -> None:
        self._main_image_pipeline = self._validate_main_image_pipeline(
            main_image_pipeline
        )
        self._main_image_rules = self._validate_main_image_rules(
            main_image_rules
        )
        self._roi_rules = self._validate_roi_rules(roi_rules)

    @property
    def main_image_pipeline(self) -> tuple[FilterInstance, ...]:
        return tuple(self._main_image_pipeline)

    @property
    def main_image_rules(self) -> tuple[CheckRule, ...]:
        return tuple(self._main_image_rules)

    @property
    def roi_rules(self) -> tuple[ROIRuleSet, ...]:
        return tuple(self._roi_rules)

    @staticmethod
    def _validate_main_image_pipeline(
        pipeline: Sequence[FilterInstance] | None,
    ) -> list[FilterInstance]:
        if pipeline is None:
            return []

        if isinstance(pipeline, (str, bytes)):
            raise ValueError("main_image_pipeline must be a sequence of FilterInstance")

        result = list(pipeline)

        if not all(isinstance(item, FilterInstance) for item in result):
            raise ValueError(
                "all main_image_pipeline items must be FilterInstance instances"
            )

        instance_ids = [item.instance_id for item in result]
        if len(instance_ids) != len(set(instance_ids)):
            raise ValueError("main image filter instance IDs must be unique")

        return result

    @staticmethod
    def _validate_main_image_rules(
        rules: Sequence[CheckRule] | None,
    ) -> list[CheckRule]:
        if rules is None:
            return []

        if isinstance(rules, (str, bytes)):
            raise ValueError("main_image_rules must be a sequence of CheckRule")

        result = list(rules)

        if not all(isinstance(item, CheckRule) for item in result):
            raise ValueError(
                "all main_image_rules items must be CheckRule instances"
            )

        rule_ids = [item.rule_id for item in result]
        if len(rule_ids) != len(set(rule_ids)):
            raise ValueError("main image rule IDs must be unique")

        return result

    @staticmethod
    def _validate_roi_rules(
        roi_rules: Sequence[ROIRuleSet] | None,
    ) -> list[ROIRuleSet]:
        if roi_rules is None:
            return []

        if isinstance(roi_rules, (str, bytes)):
            raise ValueError("roi_rules must be a sequence of ROIRuleSet")

        result = list(roi_rules)

        if not all(isinstance(item, ROIRuleSet) for item in result):
            raise ValueError("all roi_rules items must be ROIRuleSet instances")

        roi_ids = [item.roi_id for item in result]
        if len(roi_ids) != len(set(roi_ids)):
            raise ValueError("ROI IDs must be unique")

        return result

    def add_main_image_filter(self, filter_instance: FilterInstance) -> None:
        if not isinstance(filter_instance, FilterInstance):
            raise ValueError("filter_instance must be a FilterInstance")

        if any(
            item.instance_id == filter_instance.instance_id
            for item in self._main_image_pipeline
        ):
            raise ValueError("main image filter instance ID already exists")

        self._main_image_pipeline.append(filter_instance)

    def remove_main_image_filter(
        self,
        instance_id: Identifier,
    ) -> FilterInstance:
        for index, item in enumerate(self._main_image_pipeline):
            if item.instance_id == instance_id:
                return self._main_image_pipeline.pop(index)

        raise ValueError("main image filter instance not found")

    def get_main_image_filter(
        self,
        instance_id: Identifier,
    ) -> FilterInstance:
        for item in self._main_image_pipeline:
            if item.instance_id == instance_id:
                return item

        raise ValueError("main image filter instance not found")

    def add_main_image_rule(self, rule: CheckRule) -> None:
        if not isinstance(rule, CheckRule):
            raise ValueError("rule must be a CheckRule")

        if any(item.rule_id == rule.rule_id for item in self._main_image_rules):
            raise ValueError("main image rule ID already exists")

        self._main_image_rules.append(rule)

    def remove_main_image_rule(self, rule_id: Identifier) -> CheckRule:
        for index, item in enumerate(self._main_image_rules):
            if item.rule_id == rule_id:
                return self._main_image_rules.pop(index)

        raise ValueError("main image rule not found")

    def get_main_image_rule(self, rule_id: Identifier) -> CheckRule:
        for item in self._main_image_rules:
            if item.rule_id == rule_id:
                return item

        raise ValueError("main image rule not found")

    def add_roi_rule_set(self, rule_set: ROIRuleSet) -> None:
        if not isinstance(rule_set, ROIRuleSet):
            raise ValueError("rule_set must be a ROIRuleSet")

        if any(item.roi_id == rule_set.roi_id for item in self._roi_rules):
            raise ValueError("ROI rule set already exists")

        self._roi_rules.append(rule_set)

    def remove_roi_rule_set(self, roi_id: Identifier) -> ROIRuleSet:
        for index, item in enumerate(self._roi_rules):
            if item.roi_id == roi_id:
                return self._roi_rules.pop(index)

        raise ValueError("ROI rule set not found")

    def get_roi_rule_set(self, roi_id: Identifier) -> ROIRuleSet:
        for item in self._roi_rules:
            if item.roi_id == roi_id:
                return item

        raise ValueError("ROI rule set not found")
