#!/usr/bin/env python3
"""Compatibility entry point for preparing r52."""

from prepare_product import prepare as prepare_target

TARGET = "demo11-native-product-r52"


def prepare():
    prepare_target(TARGET, from_target="demo11-native-product-r51")


if __name__ == "__main__":
    prepare()
