"""
modules/wind_module.py
风场生成模块（使用CFD算子 + 自动加载地形）
"""
from operators.wind_generators.cfd_wind_operator import CFDWindOperator


class WindGenerator:
    def __init__(self):
        self.current_operator = CFDWindOperator

    def run(self, params: dict = None):
        if params is None:
            params = {}
        wind_data = self.current_operator.generate(params)
        return wind_data