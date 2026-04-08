import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap, BoundaryNorm
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import tkinter as tk

# ==========================================
# BACKEND: Simulation Logic (No GUI code here)
# ==========================================
class HeatSimulation:
    def __init__(self, rows=10, cols=10):
        self.rows = rows
        self.cols = cols
        self.grid = np.random.rand(rows, cols) * 100
        self.sensor_mask = np.zeros((rows, cols), dtype=bool)
        self.insulator_mask = np.zeros((rows,cols), dtype=bool)
        self.total_iter = 0

    def resize_grid(self, new_rows, new_cols):
        self.rows = new_rows
        self.cols = new_cols
        
        # Rebuild the grid and masks from scratch
        self.grid = np.random.rand(new_rows, new_cols) * 100
        self.sensor_mask = np.zeros((new_rows, new_cols), dtype=bool)
        self.insulator_mask = np.zeros((new_rows, new_cols), dtype=bool)
        
        self.total_iter = 0

    def smooth_grid(self):
        # Force insulators to be NaN so neighbors ignore them during averaging
        self.grid[self.insulator_mask] = np.nan

        # Vectorized smoothing using array shifting
        up = np.full_like(self.grid, np.nan)
        down = np.full_like(self.grid, np.nan)
        left = np.full_like(self.grid, np.nan)
        right = np.full_like(self.grid, np.nan)

        up[1:, :] = self.grid[:-1, :]
        down[:-1, :] = self.grid[1:, :]
        left[:, 1:] = self.grid[:, :-1]
        right[:, :-1] = self.grid[:, 1:]

        stacked_grids = np.stack([self.grid, up, down, left, right])
        new_grid = np.nanmean(stacked_grids, axis=0)

        # Re-apply sensor values
        new_grid[self.sensor_mask] = self.grid[self.sensor_mask]
        new_grid[self.insulator_mask] = np.nan

        self.grid = new_grid
        self.total_iter += 1

    def randomize_grid(self):
        self.grid[~self.sensor_mask] = np.random.rand(np.sum(~self.sensor_mask)) * 100
        self.total_iter = 0

    def clear_grid(self):
        self.insulator_mask[:,:] = False
        self.grid[~self.sensor_mask] = np.nan
        self.total_iter = 0

    def reset_sensors(self):
        self.sensor_mask[:, :] = False

    def toggle_sensor(self, i, j):
        if 0 <= i < self.rows and 0 <= j < self.cols:
            self.sensor_mask[i, j] = not self.sensor_mask[i, j]

    def set_sensor_temp(self, i, j, temp):
        if self.sensor_mask[i, j]:
            self.grid[i, j] = temp

    def toggle_insulator(self, i, j):
        if 0 <= i < self.rows and 0 <= j < self.cols:
            self.insulator_mask[i, j] = not self.insulator_mask[i, j]
            # Don't allow a cell to be a sensor and an insulator
            if not self.sensor_mask[i, j]:
                self.grid[i,j] = np.nan
            else:
                self.grid[i,j] = 20.0

# ==========================================
# FRONTEND: Tkinter/Matplotlib UI
# ==========================================
class HeatmapGUI:
    def __init__(self, simulation_backend):
        # Attach the backend simulation to the GUI
        self.sim = simulation_backend

        # Simulation running state
        self.current_iter = 0
        self.is_sim_running = False
        
        # Tkinter root
        self.root = tk.Tk()
        self.root.title("Interactive Heatmap")

        self.interpolation_options = ['nearest', 'bilinear', 'bicubic', 'gaussian'] # Not yet implemented
        self.interpolation_var = tk.StringVar(self.root)
        self.interpolation_var.set(self.interpolation_options[0])

        self._build_main_layout()
        self._setup_matplotlib_plot()
        self._bind_events()
        self.build_controls()

        self.root.mainloop()

    def _build_main_layout(self):
        # === Create frames ===
        self.heatmap_frame = tk.Frame(self.root, bg="white")
        self.sensor_frame = tk.Frame(self.root, bg="blue")
        self.control_frame = tk.Frame(self.root, bg="lightgray")

        # Place frames with grid
        self.heatmap_frame.grid(row=0, column=0, sticky="nsew")
        self.sensor_frame.grid(row=0, column=2, sticky="nsew")
        self.control_frame.grid(row=1, column=0, sticky="nsew")
        
        # === Configure root resizing ===
        self.root.grid_rowconfigure(0, weight=3)
        self.root.grid_rowconfigure(1, weight=1)
        self.root.grid_columnconfigure(0, weight=3)
        self.root.grid_columnconfigure(1, weight=0)
        self.root.grid_columnconfigure(2, weight=1)

        # === Configure internal frames to expand ===
        self.heatmap_frame.grid_rowconfigure(0, weight=1)
        self.heatmap_frame.grid_columnconfigure(0, weight=1)

        # Control Frame Weights
        for i in range(7):
            self.control_frame.grid_rowconfigure(i, weight=1)
        self.control_frame.grid_columnconfigure(0, weight=1)
        self.control_frame.grid_columnconfigure(1, weight=1)

        # Sensor Weights
        self.sensor_frame.grid_columnconfigure(0, weight=1)
        self.sensor_frame.grid_rowconfigure(0, weight=1)
        self.sensor_frame.grid_rowconfigure(1, weight=1)
        self.sensor_frame.grid_rowconfigure(2, weight=50)

        # Temperature Hovering
        self.hover_label = tk.Label(self.root, text=f"Row i, Col j: temp°C")
        self.hover_label.grid(row=1, column=2)

    def _setup_matplotlib_plot(self):
        # Matplotlib figure setup
        self.fig, self.ax = plt.subplots()
        self.colors = ['blue','cyan','yellow','orange','red']
        self.cmap = LinearSegmentedColormap.from_list('custom_heat', self.colors)
        self.cmap.set_bad(color='lightgray')
        
        # Pull grid from simulation backend
        self.im = self.ax.imshow(self.sim.grid, cmap=self.cmap, interpolation=self.interpolation_var.get(), vmin=0, vmax=100)

        self.canvas = FigureCanvasTkAgg(self.fig, master=self.heatmap_frame)
        self.canvas.get_tk_widget().grid(row=0, column=0, sticky="nsew")

        # Add colorbar linked to the heatmap
        self.cbar = self.fig.colorbar(self.im, ax=self.ax)
        self.cbar.set_label("Temperature (°)")

        # Setup sensors and insulators
        # Initial scatter (empty)
        self.sensor_scatter = self.ax.scatter([], [], c='black', s=50)
        self.insulator_scatter = self.ax.scatter([], [], c='white', marker='s', s=80, edgecolors='black')

    def _bind_events(self):
        # Bind click to place sensors
        self.canvas.mpl_connect('button_press_event', self.on_canvas_click)
        # Bind hover to temp display
        self.canvas.mpl_connect("motion_notify_event", self.on_hover)

    def build_controls(self):
        self._build_color_limit_panel()
        self._build_action_buttons()
        self._build_simulation_panel()
        self._build_sensor_panel()
        self._build_grid_setup_panel()
    
    def _build_color_limit_panel(self):
        self.temp_minmax_control = tk.Frame(self.control_frame, bg="green")
        self.temp_minmax_control.grid(row=0, column=0, sticky="nsew")

        self.temp_minmax_control.grid_rowconfigure(0, weight=1)
        for i in range(7):
            self.temp_minmax_control.grid_columnconfigure(i, weight=1)

        tk.Label(self.temp_minmax_control, text="Min:").grid(row=0, column=0, padx=5, sticky="e")
        self.min_entry = tk.Entry(self.temp_minmax_control, width=5)
        self.min_entry.insert(0, "0")
        self.min_entry.grid(row=0, column=1, padx=5, sticky="w")

        tk.Label(self.temp_minmax_control, text="Max:").grid(row=0, column=2, padx=5, sticky="e")
        self.max_entry = tk.Entry(self.temp_minmax_control, width=5)
        self.max_entry.insert(0, "100")
        self.max_entry.grid(row=0, column=3, padx=5, sticky="w")

        self.apply_button = tk.Button(self.temp_minmax_control, text="Apply", command=self.apply_clim)
        self.apply_button.grid(row=0, column=4, padx=10)

        tk.Label(self.temp_minmax_control, text="Interp:").grid(row=0, column=5, padx=5, sticky="e")
        interp_menu = tk.OptionMenu(self.temp_minmax_control, self.interpolation_var, *self.interpolation_options, command=self.apply_interpolation)
        interp_menu.grid(row=0, column=6, padx=5, sticky="w")

    def _build_action_buttons(self):
        tk.Button(self.control_frame, text="Smooth", command=self.smooth_grid).grid(row=1, column=0, sticky="nsew", padx=5, pady=5)
        tk.Button(self.control_frame, text="Randomize", command=self.randomize_grid).grid(row=2, column=0, sticky="nsew", padx=5, pady=5)
        tk.Button(self.control_frame, text="Clear Grid", command=self.clear_grid).grid(row=3, column=0, sticky="nsew", padx=5, pady=5)
        tk.Button(self.control_frame, text="Reset Sensors", command=self.reset_sensors).grid(row=4, column=0, sticky="nsew", padx=5, pady=5)

        self.click_mode = tk.StringVar(value="sensor")

        mode_frame = tk.LabelFrame(self.control_frame, text="Click Mode")
        mode_frame.grid(row=5, column=0, sticky="nsew", padx=5, pady=5)
        
        tk.Radiobutton(mode_frame, text="Place Sensor", variable=self.click_mode, value="sensor").pack(side="left", padx=5)
        tk.Radiobutton(mode_frame, text="Place Insulator", variable=self.click_mode, value="insulator").pack(side="left", padx=5)

    def _build_simulation_panel(self):
        self.run_checkbox_var = tk.BooleanVar()
        self.run_checkbox_var.set(False)

        sim_frame = tk.LabelFrame(self.control_frame, text="Simulation")
        sim_frame.grid(row=0, column=1, rowspan=5, sticky="nsew", padx=5, pady=5)

        for i in range(5):
            sim_frame.grid_rowconfigure(i, weight=1)
        sim_frame.grid_columnconfigure(0, weight=1)
        sim_frame.grid_columnconfigure(1, weight=1)

        tk.Label(sim_frame, text="Iterations:").grid(row=0, column=0, padx=5, pady=5, sticky="e")
        self.iter_entry = tk.Entry(sim_frame, width=5)
        self.iter_entry.insert(0, "50")
        self.iter_entry.grid(row=0, column=1, padx=5, pady=5, sticky="w")

        tk.Label(sim_frame, text="Delay (ms):").grid(row=1, column=0, padx=5, pady=5, sticky="e")
        self.delay_entry = tk.Entry(sim_frame, width=5)
        self.delay_entry.insert(0, "200")
        self.delay_entry.grid(row=1, column=1, padx=5, sticky="w")

        tk.Button(sim_frame, text="Run", command=self.run_simulation).grid(row=2, column=0, columnspan=2, pady=5, padx=5, sticky="nsew")
        tk.Checkbutton(sim_frame, text="Run Constantly?", variable=self.run_checkbox_var, command=self.on_checkbox_toggle).grid(row=3, column=0, columnspan=2, sticky="nsew")

        self.iteration_count = tk.Label(sim_frame, text=(f"Total Iterations: {self.sim.total_iter}"), bg="white")
        self.iteration_count.grid(row=4, column=0, columnspan=2, padx=5, pady=5, sticky="nsew")

    def _build_sensor_panel(self):
        # sensor_frame houses the control sensor panel and the label and apply button
        # sensor_panel is the control sensor panel and only contains sensors and temperatures
        tk.Label(self.sensor_frame, text="Sensor Temperatures", font=("Arial", 12, "bold")).grid(row=0, column=0, pady=5, padx=5)
        self.sensor_entries = {}

        tk.Button(self.sensor_frame, text="Apply Sensor Temps", command=self.apply_sensor_temps).grid(row=1, column=0, pady=5)

        self.sensor_panel = tk.Frame(self.sensor_frame)
        self.sensor_panel.grid(row=2, column=0, pady=10, sticky="n")
    
    def _build_grid_setup_panel(self):
        grid_frame = tk.LabelFrame(self.control_frame, text="Grid Settings")
        grid_frame.grid(row=6, column=0, columnspan=2, sticky="nsew", padx=5, pady=5)
        
        # Row input
        tk.Label(grid_frame, text="Rows:").grid(row=0, column=0, padx=5, pady=5)
        self.row_entry = tk.Entry(grid_frame, width=5)
        self.row_entry.insert(0, str(self.sim.rows))
        self.row_entry.grid(row=0, column=1, padx=5, pady=5)

        # Col input
        tk.Label(grid_frame, text="Cols:").grid(row=0, column=2, padx=5, pady=5)
        self.col_entry = tk.Entry(grid_frame, width=5)
        self.col_entry.insert(0, str(self.sim.cols))
        self.col_entry.grid(row=0, column=3, padx=5, pady=5)

        # Apply button
        tk.Button(grid_frame, text="Resize", command=self.apply_grid_resize).grid(row=0, column=4, padx=10, pady=5)

    def on_hover(self, event):
        if event.xdata is None or event.ydata is None:
            return
        i = int(round(event.ydata))
        j = int(round(event.xdata))
        if 0 <= i < self.sim.rows and 0 <= j < self.sim.cols:
            temp = self.sim.grid[i,j]
            self.hover_label.config(text=f"Row {i}, Col {j}: {temp:.2f}°C")

    def update_iterations(self):
        self.iteration_count.config(text=f"Iterations: {self.sim.total_iter}")

    def update_heatmap(self):
        self.im.set_data(self.sim.grid)

        # Update Sensors
        ys, xs = np.where(self.sim.sensor_mask)
        if len(xs) > 0:
            self.sensor_scatter.set_offsets(np.c_[xs, ys])
        else:
            self.sensor_scatter.set_offsets(np.empty((0, 2)))

        # Update Insulators
        yi, xi = np.where(self.sim.insulator_mask)
        if len(xi) > 0:
            self.insulator_scatter.set_offsets(np.c_[xi,yi])
        else:
            self.insulator_scatter.set_offsets(np.empty((0,2)))

        self.canvas.draw()

    def update_sensor_panel(self):
        for widget in self.sensor_panel.winfo_children():
            widget.destroy()
        self.sensor_entries.clear()

        sensor_positions = np.argwhere(self.sim.sensor_mask)
        for (i, j) in sensor_positions:
            frame = tk.Frame(self.sensor_panel)
            frame.pack(pady=2, anchor="w")

            tk.Label(frame, text=f"({i},{j})").pack(side="left", padx=5)
            entry = tk.Entry(frame, width=6)
            entry.insert(0, f"{self.sim.grid[i,j]:.1f}")
            entry.pack(side="left")
            self.sensor_entries[(i,j)] = entry

    def apply_sensor_temps(self):
        for (i, j), entry in self.sensor_entries.items():
            try:
                val = float(entry.get())
                self.sim.set_sensor_temp(i, j, val)
            except ValueError:
                print(f"Invalid input for sensor ({i},{j})")
        self.update_heatmap()

    def apply_clim(self):
        try:
            self.im.set_clim(vmin=float(self.min_entry.get()), vmax=float(self.max_entry.get()))
            self.canvas.draw()
        except ValueError:
            print("Please enter valid numbers.")

    def apply_interpolation(self, *args):
        self.im.set_interpolation(self.interpolation_var.get())
        self.canvas.draw()

    def apply_grid_resize(self):
        try:
            new_rows = int(self.row_entry.get())
            new_cols = int(self.col_entry.get())
            if new_rows <= 0 or new_cols <= 0:
                print("Dimensions must be greater than zero.")
                return
        except ValueError:
            print("Invalid dimensions. Please enter integers.")
            return
            
        # Update the math backend
        self.sim.resize_grid(new_rows, new_cols)
        
        # Tell Matplotlib the array size has physically changed boundaries
        # Extent mapping format is [Left, Right, Bottom, Top]
        self.im.set_extent([-0.5, new_cols - 0.5, new_rows - 0.5, -0.5])
        self.ax.set_xlim(-0.5, new_cols - 0.5)
        self.ax.set_ylim(new_rows - 0.5, -0.5)
        
        # Update the UI to reflect the wiped, resized grid
        self.update_iterations()
        self.update_sensor_panel()
        self.update_heatmap()

    # --- Wrapper methods to talk to the backend ---
    def randomize_grid(self):
        self.sim.randomize_grid()
        self.update_iterations()
        self.update_heatmap()

    def smooth_grid(self):
        self.sim.smooth_grid()
        self.update_iterations()
        self.update_heatmap()
    
    def clear_grid(self):
        self.sim.clear_grid()
        self.update_iterations()
        self.update_heatmap()

    def reset_sensors(self):
        self.sim.reset_sensors()
        self.update_heatmap()
        self.update_sensor_panel()

    def on_canvas_click(self, event):
        if event.xdata is None or event.ydata is None:
            return
        i = int(round(event.ydata))
        j = int(round(event.xdata))
        
        if self.click_mode.get() == "sensor":
            self.sim.toggle_sensor(i, j)
            self.update_sensor_panel()
        elif self.click_mode.get() == "insulator":
            self.sim.toggle_insulator(i, j)

        self.update_heatmap()
        

    def on_checkbox_toggle(self):
        if self.run_checkbox_var.get():
            # If checked, start running constantly (if not already running)
            if not self.is_sim_running:
                self.run_simulation()
        else:
            # If unchecked, immediately flag the simulation to stop
            self.is_sim_running = False

    # --- Simulation loop (stays in GUI because of Tkinter's .after) ---
    def run_simulation(self):
        if self.is_sim_running:
            print("Simulation is already running.")
            return
        try:
            self.iterations = int(self.iter_entry.get())
        except ValueError:
            print("Invalid iteration values")
            return
        self.current_iter = 0

        self.is_sim_running = True
        self.step_simulation()

    def step_simulation(self):
        # If simulation was stopped (unchecking continuosly running box), abort loop
        if not self.is_sim_running:
            return

        try:
            self.delay = int(self.delay_entry.get())
        except ValueError:
            print("Invalid delay value. Set to 200 ms.")
            self.delay = 200
        
        is_constant_run = self.run_checkbox_var.get()

        if self.current_iter < self.iterations or is_constant_run:
            self.is_sim_running = True
            self.smooth_grid()
            self.current_iter += 1
            self.root.after(self.delay, self.step_simulation)
        else:
            self.is_sim_running = False

# ==========================================
# EXECUTION
# ==========================================
if __name__ == "__main__":
    # 1. Create the backend
    sim_backend = HeatSimulation(rows=15, cols=15)
    
    # 2. Pass it into the frontend
    app = HeatmapGUI(sim_backend)
