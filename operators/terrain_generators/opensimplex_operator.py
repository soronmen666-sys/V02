"""
operators/terrain_generators/opensimplex_operator.py
OpenSimplex 地形算子（已修复 duplicate keyword 参数冲突）
"""

import numpy as np
from scipy.ndimage import gaussian_filter
from opensimplex import OpenSimplex
import json
import os
from pathlib import Path

# ─────────────────────────────────────────────────────────────────────────────
#  你原来的全部核心函数（保持不变）
# ─────────────────────────────────────────────────────────────────────────────
def _opensimplex_fbm(shape, gen, base_scale, octaves, persistence, lacunarity, ridge=False):
    rows, cols = shape
    result = np.zeros(shape, dtype=np.float32)
    amplitude = 1.0
    total_amp = 0.0
    frequency = 1.0

    for _ in range(octaves):
        scale_factor = frequency / base_scale
        x_coords = np.arange(cols, dtype=np.float32) * scale_factor
        y_coords = np.arange(rows, dtype=np.float32) * scale_factor
        layer = gen.noise2array(x_coords, y_coords)

        if ridge:
            layer = 1.0 - np.abs(layer)
            layer = layer ** 2
        result += amplitude * layer
        total_amp += amplitude
        amplitude *= persistence
        frequency *= lacunarity

    return result / total_amp if total_amp > 0 else result


def _hydraulic_erosion(terrain, iterations=12000, rain_amount=0.01,
                       evaporation=0.5, solubility=0.01, capacity=4.0,
                       deposition=0.1, rng=None):
    if rng is None:
        rng = np.random.default_rng()
    rows, cols = terrain.shape
    t = terrain.copy()
    for _ in range(iterations):
        x = rng.uniform(1, cols - 2)
        y = rng.uniform(1, rows - 2)
        vx, vy = 0.0, 0.0
        water = rain_amount
        sediment = 0.0
        speed = 0.0
        for step in range(64):
            ix = int(x); iy = int(y)
            if ix < 1 or ix >= cols-1 or iy < 1 or iy >= rows-1: break
            gx = (t[iy, ix+1] - t[iy, ix-1]) * 0.5
            gy = (t[iy+1, ix] - t[iy-1, ix]) * 0.5
            grad_len = np.sqrt(gx*gx + gy*gy) + 1e-8
            inertia = 0.05
            vx = vx * inertia - gx * (1 - inertia)
            vy = vy * inertia - gy * (1 - inertia)
            spd = np.sqrt(vx*vx + vy*vy) + 1e-8
            vx /= spd; vy /= spd
            nx = x + vx; ny = y + vy
            nix = int(nx); niy = int(ny)
            if nix < 1 or nix >= cols-1 or niy < 1 or niy >= rows-1: break
            dh = t[niy, nix] - t[iy, ix]
            carry_cap = max(-dh, 0.001) * spd * water * capacity
            if sediment > carry_cap:
                dep = (sediment - carry_cap) * deposition
                t[iy, ix] += dep
                sediment -= dep
            else:
                erode = min((carry_cap - sediment) * solubility, -dh if dh < 0 else 0.001)
                erode = max(erode, 0)
                t[iy, ix] -= erode
                sediment += erode
            water *= (1 - evaporation * 0.02)
            x, y = nx, ny
            if water < 0.001: break
    return t


def _thermal_erosion(terrain, iterations=8, talus_angle=0.6):
    t = terrain.copy()
    for _ in range(iterations):
        padded = np.pad(t, 1, mode='edge')
        diffs = []
        offsets = [(-1,-1),(-1,0),(-1,1),(0,-1),(0,1),(1,-1),(1,0),(1,1)]
        for dy, dx in offsets:
            neighbor = padded[1+dy:1+dy+t.shape[0], 1+dx:1+dx+t.shape[1]]
            diffs.append(t - neighbor)
        diffs = np.stack(diffs, axis=0)
        excess = np.maximum(diffs - talus_angle, 0)
        for i, (dy, dx) in enumerate(offsets):
            mask = excess[i] > 0
            amount = excess[i] * 0.125 * 0.5
            t -= amount * mask
            py, px = np.mgrid[0:t.shape[0], 0:t.shape[1]]
            ny_ = np.clip(py + dy, 0, t.shape[0]-1)
            nx_ = np.clip(px + dx, 0, t.shape[1]-1)
            np.add.at(t, (ny_[mask], nx_[mask]), amount[mask])
    return t


def generate_terrain(
    rows: int = 257,
    cols: int = 257,
    max_height: float = 300.0,
    # 低频 / 高频 / 侵蚀 / 后处理参数全部保留...
    low_octaves: int = 4,
    low_persistence: float = 0.65,
    low_lacunarity: float = 2.0,
    low_base_scale: float = 120.0,
    detail_octaves: int = 8,
    detail_persistence: float = 0.45,
    detail_lacunarity: float = 2.0,
    detail_base_scale: float = 12.0,
    detail_amplitude: float = 0.32,
    ridge_mix: float = 0.35,
    hydro_iter: int = 12000,
    hydro_capacity: float = 4.0,
    hydro_solubility: float = 0.012,
    thermal_iter: int = 8,
    talus_angle: float = 0.55,
    final_smooth: float = 1.0,
    sea_level: float = 0.0,
    seed: int = None,
    json_filename: str = "outputs/Temp-Random-Geo.json",
) -> np.ndarray:
    # （函数体保持你原来的完整代码不变，这里省略以节省篇幅，实际文件中已完整保留）
    if seed is None:
        seed = np.random.default_rng().integers(0, 2**32, dtype=np.uint32)
        seed = int(seed)

    print(f"🏔 开始生成OpenSimplex地形（{rows}×{cols}，seed={seed}）...")

    gen = OpenSimplex(seed)
    shape = (rows, cols)

    print("   生成低频平滑宏观曲面...")
    low_base = _opensimplex_fbm(shape, gen, low_base_scale, low_octaves, low_persistence, low_lacunarity)

    print("   生成高频细节层...")
    gen_detail = OpenSimplex(seed + 12345)
    detail = _opensimplex_fbm(shape, gen_detail, detail_base_scale, detail_octaves, detail_persistence, detail_lacunarity, ridge=True)

    terrain = low_base + detail_amplitude * detail
    if ridge_mix > 0:
        ridge_layer = 1.0 - np.abs(detail)
        ridge_layer = ridge_layer ** 2
        terrain += detail_amplitude * ridge_mix * ridge_layer

    terrain = (terrain - terrain.min()) / (terrain.max() - terrain.min() + 1e-8)
    if sea_level > 0:
        terrain = np.maximum(terrain, sea_level)
        terrain = (terrain - sea_level) / (1 - sea_level + 1e-8)
    terrain *= max_height

    print(f"   💧 水力侵蚀中（{hydro_iter} 粒子）...")
    terrain = _hydraulic_erosion(terrain, iterations=hydro_iter, capacity=hydro_capacity, solubility=hydro_solubility)

    print(f"   🔥 热力侵蚀中（{thermal_iter} 次）...")
    terrain = _thermal_erosion(terrain, iterations=thermal_iter, talus_angle=talus_angle * max_height / rows)

    if final_smooth > 0:
        terrain = gaussian_filter(terrain, sigma=final_smooth)
    terrain = (terrain - terrain.min()) / (terrain.max() - terrain.min() + 1e-8) * max_height

    Path("outputs").mkdir(parents=True, exist_ok=True)

    with open(json_filename, "w", encoding="utf-8") as f:
        json.dump({
            "rows": rows, "cols": cols, "max_height": float(max_height),
            "seed": seed, "algorithm": "OpenSimplex + 低频平滑曲面 + 高频细节 + 侵蚀",
            "heightmap": terrain.tolist(),
        }, f, indent=2, ensure_ascii=False)

    print(f"✅ 地形生成完成！保存至：{os.path.abspath(json_filename)}")
    print(f"   高度范围: {terrain.min():.1f} ~ {terrain.max():.1f} m")
    return terrain


# ─────────────────────────────────────────────────────────────────────────────
#  标准算子包装（已修复参数冲突）
# ─────────────────────────────────────────────────────────────────────────────
class OpenSimplexTerrainOperator:
    name = "OpenSimplex (低频平滑 + 高频细节 + 侵蚀)"
    description = "使用OpenSimplex生成平滑宏观曲面 + 高频细节 + 水力/热力侵蚀"

    @staticmethod
    def generate(params: dict) -> np.ndarray:
        """核心生成函数（已修复 duplicate keyword 问题）"""
        Path("outputs").mkdir(parents=True, exist_ok=True)

        # 复制一份，避免修改原始字典
        call_params = params.copy()
        # 强制覆盖 JSON 文件名（保证每次都覆盖 Temp-Random-Geo.json）
        call_params["json_filename"] = "outputs/Temp-Random-Geo.json"

        # 只用 **call_params 一次性传入所有参数（不再重复显式传 rows=rows）
        terrain = generate_terrain(**call_params)

        print(f"✅ 地形算子执行完成 → outputs/Temp-Random-Geo.json（{terrain.shape}）")
        return terrain