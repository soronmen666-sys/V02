"""
modules/terrain_module.py
地形生成模块：从算子库读取算子 → 生成随机地形 → 覆盖 Temp-Random-Geo.json
"""
from operators.terrain_generators.opensimplex_operator import OpenSimplexTerrainOperator
import json
from pathlib import Path


class TerrainGenerator:
    def __init__(self):
        self.current_operator = OpenSimplexTerrainOperator  # 第一个算子（后续GUI可切换）

    def run(self, params: dict = None):
        if params is None:
            params = {}  # GUI会传入用户调节的参数
        terrain = self.current_operator.generate(params)
        return terrain