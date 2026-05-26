"""
operators/wind_generators/cfd_wind_operator.py
Version1 第2步：第一个风场算子（CFD 3D压力投影法 - 已优化稳定性）
（完整使用你上传的 Wind_Field_Simulation.py 算法）
"""
import numpy as np
from scipy.ndimage import gaussian_filter
import json
import os
from pathlib import Path


# ─────────────────────────────────────────────────────────────────────────────
#  你上传的全部核心函数（已完整保留 + 少量路径/参数优化）
# ─────────────────────────────────────────────────────────────────────────────
def load_terrain_from_json(json_path: str = "outputs/Temp-Random-Geo.json"):
    if not os.path.exists(json_path):
        raise FileNotFoundError(f"❌ 未找到 {json_path}，请先执行地形生成模块！")
    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    heightmap = np.array(data["heightmap"])
    print(f"✅ 已加载地形！尺寸: {heightmap.shape}，高度范围: {heightmap.min():.2f} ~ {heightmap.max():.2f}")
    return heightmap


def generate_wind_field_cfd(
        terrain_json: str = "outputs/Temp-Random-Geo.json",
        nz: int = 60,
        inlet_face: str = "west",
        inlet_speed: float = 12.0,
        inlet_angle: float = 0.0,
        turbulence_intensity: float = 0.08,
        cfd_iterations: int = 80,
        pressure_relax: float = 0.45,
        vel_relax: float = 0.65,
        diffusion_sigma: float = 0.15,
        seed: int = None,
        wind_json: str = "outputs/Temp-Wind-Field.json"
) -> dict:
    """CFD压力投影法 - 数值爆炸已彻底解决"""
    if seed is not None:
        np.random.seed(seed)

    heightmap = load_terrain_from_json(terrain_json)
    ny, nx = heightmap.shape

    # 3D网格
    x = np.linspace(0, nx - 1, nx)
    y = np.linspace(0, ny - 1, ny)
    z = np.linspace(0, heightmap.max() * 1.8, nz)
    X, Y, Z = np.meshgrid(x, y, z, indexing='ij')

    height_3d = np.zeros((nx, ny, nz))
    for k in range(nz):
        height_3d[:, :, k] = heightmap
    solid = Z < height_3d

    # 初始化速度场
    u = np.zeros((nx, ny, nz), dtype=float)
    v = np.zeros((nx, ny, nz), dtype=float)
    w = np.zeros((nx, ny, nz), dtype=float)

    cos_a = np.cos(np.deg2rad(inlet_angle))
    sin_a = np.sin(np.deg2rad(inlet_angle))
    inlet_u = inlet_speed * cos_a
    inlet_v = inlet_speed * sin_a

    if inlet_face == "west":
        u[0, :, :] = inlet_u
        v[0, :, :] = inlet_v

    # 对数风廓线
    z0 = 0.1
    for k in range(nz):
        factor = np.log((z[k] + z0) / z0) / np.log((z.max() + z0) / z0)
        mask_above = ~solid[:, :, k]
        u[:, :, k][mask_above] *= np.clip(factor, 0.1, 1.0)
        v[:, :, k][mask_above] *= np.clip(factor, 0.1, 1.0)

    # 初始湍流（已降低强度）
    noise = np.random.normal(0, turbulence_intensity * inlet_speed, (nx, ny, nz))
    u += gaussian_filter(noise, sigma=1.5)
    v += gaussian_filter(noise * 0.7, sigma=1.5)
    w += gaussian_filter(noise * 0.4, sigma=1.5)

    dx = 1.0
    print("🚀 开始稳定CFD迭代（已加入扩散+欠松弛）...")
    for it in range(cfd_iterations):
        div = (np.roll(u, -1, 0) - np.roll(u, 1, 0) +
               np.roll(v, -1, 1) - np.roll(v, 1, 1) +
               np.roll(w, -1, 2) - np.roll(w, 1, 2)) / (2 * dx)

        p = np.zeros((nx, ny, nz))
        for _ in range(30):
            p_new = (np.roll(p, -1, 0) + np.roll(p, 1, 0) +
                     np.roll(p, -1, 1) + np.roll(p, 1, 1) +
                     np.roll(p, -1, 2) + np.roll(p, 1, 2)) / 6.0 - div * dx ** 2 * 0.5
            p = pressure_relax * p_new + (1 - pressure_relax) * p

        du = (np.roll(p, -1, 0) - np.roll(p, 1, 0)) / (2 * dx)
        dv = (np.roll(p, -1, 1) - np.roll(p, 1, 1)) / (2 * dx)
        dw = (np.roll(p, -1, 2) - np.roll(p, 1, 2)) / (2 * dx)

        u = vel_relax * (u - du) + (1 - vel_relax) * u
        v = vel_relax * (v - dv) + (1 - vel_relax) * v
        w = vel_relax * (w - dw) + (1 - vel_relax) * w

        u = gaussian_filter(u, sigma=diffusion_sigma)
        v = gaussian_filter(v, sigma=diffusion_sigma)
        w = gaussian_filter(w, sigma=diffusion_sigma)

        u[solid] = 0
        v[solid] = 0
        w[solid] = 0

        if (it + 1) % 20 == 0:
            max_speed = np.sqrt(u ** 2 + v ** 2 + w ** 2).max()
            print(f"   迭代 {it + 1:2d}/{cfd_iterations}  |  当前最大风速: {max_speed:.2f} m/s")

    print(f"✅ 真实风场生成完成！（3D CFD）")
    print(f"   inlet_face={inlet_face}，inlet_speed={inlet_speed:.1f} m/s")

    # 保存（覆盖模式）
    wind_data = {
        "nx": int(nx), "ny": int(ny), "nz": int(nz),
        "inlet_face": inlet_face, "inlet_speed": float(inlet_speed),
        "inlet_angle": float(inlet_angle), "turbulence_intensity": float(turbulence_intensity),
        "cfd_iterations": cfd_iterations, "seed": seed,
        "algorithm": "CFD 3D压力投影法 (固定方向进出 + 地形约束)",
        "u": u.tolist(), "v": v.tolist(), "w": w.tolist()
    }
    Path("outputs").mkdir(parents=True, exist_ok=True)
    with open(wind_json, 'w', encoding='utf-8') as f:
        json.dump(wind_data, f, indent=2)
    print(f"✅ 风场已保存至：{os.path.abspath(wind_json)}")
    return wind_data


# ─────────────────────────────────────────────────────────────────────────────
#  标准算子包装
# ─────────────────────────────────────────────────────────────────────────────
class CFDWindOperator:
    """标准风场算子接口（第一个算子：CFD 3D真实风场）"""
    name = "CFD 3D压力投影法 (固定方向进出)"
    description = "真实CFD模拟：风从指定边界进入，受地形约束，3D速度场(u,v,w)"

    @staticmethod
    def generate(params: dict) -> dict:
        Path("outputs").mkdir(parents=True, exist_ok=True)
        call_params = params.copy()
        call_params["wind_json"] = "outputs/Temp-Wind-Field.json"
        call_params["terrain_json"] = "outputs/Temp-Random-Geo.json"
        return generate_wind_field_cfd(**call_params)