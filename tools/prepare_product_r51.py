#!/usr/bin/env python3
"""Compatibility entry point for preparing r51."""

from prepare_product import prepare as prepare_target

TARGET = "demo11-native-product-r51"


def prepare():
    prepare_target(TARGET)


if __name__ == "__main__":
    prepare()
