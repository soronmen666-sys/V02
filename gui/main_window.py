"""
gui/main_window.py
GUI客户端（严格按最新Instructions图片设计）
左侧Listbox切换 + 右侧动态操作界面（无顶部Tab）
"""
import tkinter as tk
from tkinter import ttk
from tkinter import messagebox
from modules.terrain_module import TerrainGenerator
from modules.wind_module import WindGenerator

class MainWindow:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("🌍 智能风场 & 花粉追踪程序 - GUI客户端 (Version1)")
        self.root.geometry("1680x980")

        self.current_module_index = 0  # 当前选中的模块

        self.create_left_pipeline()
        self.create_right_panel()      # 右侧动态区域

        # 底部全局执行按钮
        btn_frame = ttk.Frame(self.root)
        btn_frame.pack(side="bottom", fill="x", padx=15, pady=10)
        self.run_btn = ttk.Button(btn_frame, text="🚀 执行当前模块", command=self.run_current)
        self.run_btn.pack(side="left", padx=5)

    def create_left_pipeline(self):
        """左侧边框：严格按照图片中的10条文字"""
        frame = ttk.LabelFrame(self.root, text="模块安装流程 (Version1 严格顺序)", padding=10)
        frame.pack(side="left", fill="y", padx=10, pady=10)

        self.module_list = [
            "1. 使用随机程序定义地形（离散化地形，边界为方块）",
            "2. 使用随机程序定义随机的真实风场（固定方向进入后流出）",
            "3. 随机花源地，花园地可以是多块",
            "4. 根据实际风场计算实际花粉场",
            "5. 使用随机程序随机传感器的位置（可自由移动）",
            "6. 根据传感器数值通过智能算法反推风场",
            "7. 根据传感器数与反推风场值通过智能算法反推花粉场",
            "8. 智能算法推算传感器下一步移动（最小化风场误差）",
            "9. 智能算法推算传感器下一步移动（最小化花粉场误差）",
            "10. 绘制程序"
        ]

        self.left_listbox = tk.Listbox(frame, width=55, height=22, font=("Microsoft YaHei", 10))
        for item in self.module_list:
            self.left_listbox.insert("end", item)
        self.left_listbox.pack(fill="both", expand=True)

        # 点击左侧 → 刷新右侧操作界面
        self.left_listbox.bind("<<ListboxSelect>>", self.on_left_select)
        self.left_listbox.selection_set(0)   # 默认选中第1步

    def create_right_panel(self):
        """右侧动态操作界面容器"""
        self.right_frame = ttk.LabelFrame(self.root, text="操作界面", padding=15)
        self.right_frame.pack(side="right", fill="both", expand=True, padx=10, pady=10)

        # 第一次创建第1步界面
        self.refresh_right_panel()

    def on_left_select(self, event=None):
        """左侧点击 → 动态刷新右侧操作界面"""
        selection = self.left_listbox.curselection()
        if selection:
            self.current_module_index = selection[0]
            self.refresh_right_panel()

    def refresh_right_panel(self):
        """清空右侧并重建当前模块的操作界面"""
        # 清空旧控件
        for widget in self.right_frame.winfo_children():
            widget.destroy()

        idx = self.current_module_index
        title = self.module_list[idx]

        # 标题
        ttk.Label(self.right_frame, text=title, font=("Microsoft YaHei", 14, "bold")).pack(pady=8)

        if idx == 0:   # 第1步：地形生成
            ttk.Label(self.right_frame, text="当前算子：OpenSimplex (低频平滑 + 高频细节 + 侵蚀)",
                      foreground="blue", font=("Microsoft YaHei", 11)).pack(pady=5)
            self.create_terrain_panel(self.right_frame)

        elif idx == 1: # 第2步：真实风场
            ttk.Label(self.right_frame, text="当前算子：CFD 3D压力投影法 (固定方向进出)",
                      foreground="blue", font=("Microsoft YaHei", 11)).pack(pady=5)
            self.create_wind_panel(self.right_frame)

        else:          # 其他步骤：占位
            ttk.Label(self.right_frame, text=f"🔨 第 {idx+1} 步 正在开发中...\n\n此处将放置对应算子参数面板\n（算子库子文件夹已预留）",
                      font=("Microsoft YaHei", 12), foreground="gray").pack(pady=120)

    # ==================== 第1步：地形参数面板 ====================
    def create_terrain_panel(self, parent):
        inner = ttk.Frame(parent)
        inner.pack(fill="both", expand=True, pady=10)

        self.terrain_params = {
            "rows": tk.IntVar(value=257), "cols": tk.IntVar(value=257),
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
            "seed": tk.StringVar(value="None"),
        }

        row = 0
        for key, var in self.terrain_params.items():
            ttk.Label(inner, text=key + ":").grid(row=row, column=0, sticky="w", padx=10, pady=4)
            ttk.Entry(inner, textvariable=var, width=25).grid(row=row, column=1, sticky="ew", padx=10, pady=4)
            row += 1

    # ==================== 第2步：风场参数面板 ====================
    def create_wind_panel(self, parent):
        inner = ttk.Frame(parent)
        inner.pack(fill="both", expand=True, pady=10)

        self.wind_params = {
            "nz": tk.IntVar(value=60),
            "inlet_face": tk.StringVar(value="west"),
            "inlet_speed": tk.DoubleVar(value=12.0),
            "inlet_angle": tk.DoubleVar(value=0.0),
            "turbulence_intensity": tk.DoubleVar(value=0.08),
            "cfd_iterations": tk.IntVar(value=80),
            "pressure_relax": tk.DoubleVar(value=0.45),
            "vel_relax": tk.DoubleVar(value=0.65),
            "diffusion_sigma": tk.DoubleVar(value=0.15),
            "seed": tk.StringVar(value="None"),
        }

        row = 0
        for key, var in self.wind_params.items():
            ttk.Label(inner, text=key + ":").grid(row=row, column=0, sticky="w", padx=10, pady=4)
            if key == "inlet_face":
                ttk.Combobox(inner, textvariable=var, values=["west","east","south","north"], state="readonly", width=22).grid(row=row, column=1, sticky="ew", padx=10, pady=4)
            else:
                ttk.Entry(inner, textvariable=var, width=25).grid(row=row, column=1, sticky="ew", padx=10, pady=4)
            row += 1

    def run_current(self):
        idx = self.current_module_index
        if idx == 0:
            self.run_terrain()
        elif idx == 1:
            self.run_wind()
        else:
            messagebox.showinfo("开发中", f"第 {idx+1} 步模块正在开发中...\n\n我们将按顺序继续实现传感器、花粉、反推、移动优化等算子。")

    def run_terrain(self):
        params = {k: v.get() for k, v in self.terrain_params.items()}
        if params.get("seed") in ["None", ""]:
            params["seed"] = None
        try:
            TerrainGenerator().run(params)
            messagebox.showinfo("🎉 成功", "地形生成完毕！\noutputs/Temp-Random-Geo.json 已覆盖")
        except Exception as e:
            messagebox.showerror("错误", f"地形生成失败：{e}")

    def run_wind(self):
        params = {k: v.get() for k, v in self.wind_params.items()}
        if params.get("seed") in ["None", ""]:
            params["seed"] = None
        try:
            WindGenerator().run(params)
            messagebox.showinfo("🎉 成功", "3D真实风场生成完毕！\noutputs/Temp-Wind-Field.json 已覆盖")
        except Exception as e:
            messagebox.showerror("错误", f"风场生成失败：{e}")

if __name__ == "__main__":
    MainWindow().root.mainloop()