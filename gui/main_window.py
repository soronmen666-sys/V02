"""
gui/main_window.py
简化版GUI（已删除查看JSON功能，专注实验版单地图覆盖）
"""
import tkinter as tk
from tkinter import ttk
from tkinter import messagebox   # 单独导入，避免 messagebox 错误
from modules.terrain_module import TerrainGenerator

class MainWindow:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("🌍 智能风场 & 花粉追踪程序 - GUI客户端 (Version1 实验版)")
        self.root.geometry("1400x900")

        # 左侧：模块流程导航（严格按你的安装顺序排列）
        self.create_module_pipeline()

        # 右侧：当前模块参数面板（可调节所有算子参数）
        self.create_parameter_panel()

        # 底部：仅保留执行按钮
        btn_frame = ttk.Frame(self.root)
        btn_frame.pack(side="bottom", fill="x", padx=10, pady=10)
        ttk.Button(btn_frame, text="🚀 执行地形生成模块", command=self.run_terrain).pack(side="left", padx=5)

    def create_module_pipeline(self):
        frame = ttk.LabelFrame(self.root, text="模块安装流程（Version1 严格顺序）", padding=10)
        frame.pack(side="left", fill="y", padx=10, pady=10)
        modules = [
            "1. 地形生成 ← 当前",
            "2. 真实风场生成",
            "3. 随机传感器布置",
            "4. 智能反推风场",
            "5. 智能优化传感器移动",
            "6. 可视化绘制（3D+误差图）"
        ]
        for name in modules:
            lbl = ttk.Label(frame, text=name, font=("Arial", 11, "bold"))
            lbl.pack(pady=5, anchor="w")
            if "地形生成" in name:
                lbl.config(foreground="blue")

    def create_parameter_panel(self):
        frame = ttk.LabelFrame(self.root, text="当前模块：地形生成算子 (OpenSimplex)", padding=15)
        frame.pack(side="right", fill="both", expand=True, padx=10, pady=10)

        # 算子选择（未来可扩展）
        ttk.Label(frame, text="选择地形算子：").grid(row=0, column=0, sticky="w", pady=5)
        self.operator_var = tk.StringVar(value="OpenSimplex (低频平滑 + 高频细节 + 侵蚀)")
        ttk.Combobox(frame, textvariable=self.operator_var,
                     values=["OpenSimplex (低频平滑 + 高频细节 + 侵蚀)"],
                     state="readonly", width=50).grid(row=0, column=1, sticky="ew", pady=5)

        # 参数调节区（所有算子参数全部可调）
        self.params = {
            "rows": tk.IntVar(value=257),
            "cols": tk.IntVar(value=257),
            "max_height": tk.DoubleVar(value=300.0),
            "low_base_scale": tk.DoubleVar(value=120.0),
            "detail_base_scale": tk.DoubleVar(value=12.0),
            "detail_amplitude": tk.DoubleVar(value=0.32),
            "ridge_mix": tk.DoubleVar(value=0.35),
            "hydro_iter": tk.IntVar(value=12000),
            "hydro_capacity": tk.DoubleVar(value=4.0),
            "hydro_solubility": tk.DoubleVar(value=0.012),
            "thermal_iter": tk.IntVar(value=8),
            "talus_angle": tk.DoubleVar(value=0.55),
            "final_smooth": tk.DoubleVar(value=1.0),
            "seed": tk.StringVar(value="None"),   # None 表示每次随机
        }

        row = 1
        for key, var in self.params.items():
            ttk.Label(frame, text=key + ":").grid(row=row, column=0, sticky="w", pady=2)
            if key == "seed":
                ttk.Entry(frame, textvariable=var, width=20).grid(row=row, column=1, sticky="ew", pady=2)
            else:
                ttk.Entry(frame, textvariable=var, width=20).grid(row=row, column=1, sticky="ew", pady=2)
            row += 1

        ttk.Label(frame, text="（所有参数实时生效，下次运行自动使用）", foreground="gray").grid(row=row, column=0, columnspan=2, pady=10)

    def run_terrain(self):
        # 收集参数
        params = {k: v.get() for k, v in self.params.items()}
        if params["seed"] == "None" or params["seed"] == "":
            params["seed"] = None
        else:
            params["seed"] = int(params["seed"])

        try:
            TerrainGenerator().run(params)
            messagebox.showinfo("🎉 成功", "地形生成完毕！\n文件已覆盖 → outputs/Temp-Random-Geo.json\n\n下次运行将生成全新随机地形！")
        except Exception as e:
            messagebox.showerror("错误", f"生成失败：{e}")

if __name__ == "__main__":
    MainWindow().root.mainloop()