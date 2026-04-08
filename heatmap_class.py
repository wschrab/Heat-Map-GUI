import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap, BoundaryNorm
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import tkinter as tk

class HeatmapGUI:
    def __init__(self, rows=10, cols=10):
        self.rows = rows
        self.cols = cols
        self.grid = np.random.uniform(0, 100, (rows, cols)) # Generate random values 0-100 over the whole grid
        self.sensor_mask = np.zeros((rows,cols), dtype=bool)

        # Simulation setup
        self.total_iter = 0
        self.current_iter = 0
        self.iteration_count = 0
        self.is_sim_running = False
        
        #Tkinter root
        self.root = tk.Tk()
        self.root.title("Interactive Heatmap")

        # Allow the user to choose interpolation method
        self.interpolation_options = ['nearest', 'bilinear', 'bicubic', 'gaussian']
        self.interpolation_var = tk.StringVar(self.root)
        self.interpolation_var.set(self.interpolation_options[0]) # Sets the default value to nearest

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
        self.root.grid_rowconfigure(0, weight=3)       # row expands vertically
        self.root.grid_rowconfigure(1, weight=1)
        self.root.grid_columnconfigure(0, weight=3)    # heatmap takes 3x space
        self.root.grid_columnconfigure(1, weight=0)    # controls take 1x space
        self.root.grid_columnconfigure(2, weight=1)

        # === Configure internal frames to expand ===
        self.heatmap_frame.grid_rowconfigure(0, weight=1)
        self.heatmap_frame.grid_columnconfigure(0, weight=1)

        # Control Frame Weights
        self.control_frame.grid_rowconfigure(0, weight=1)
        self.control_frame.grid_rowconfigure(1, weight=1)
        self.control_frame.grid_rowconfigure(2, weight=1)
        self.control_frame.grid_rowconfigure(3, weight=1)
        self.control_frame.grid_rowconfigure(4, weight=1)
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
        self.cmap   = LinearSegmentedColormap.from_list('custom_heat', self.colors)
        self.cmap.set_bad(color='lightgray') # invalid cells show as grey
        self.im = self.ax.imshow(self.grid, cmap=self.cmap, interpolation=self.interpolation_var.get(), vmin=0, vmax=100)

        self.canvas = FigureCanvasTkAgg(self.fig, master=self.heatmap_frame)
        self.canvas.get_tk_widget().grid(row=0, column=0, sticky="nsew")

        # Add colorbar linked to the heatmap
        self.cbar = self.fig.colorbar(self.im, ax=self.ax)
        self.cbar.set_label("Temperature (°)")

        # Setup sensors
        # Initial scatter for sensors (empty)
        self.sensor_scatter = self.ax.scatter([], [], c='black', s=50)

    def _bind_events(self):
        # Bind click to place sensors
        self.canvas.mpl_connect('button_press_event', self.place_sensor)
        # Bind hover to temp display
        self.canvas.mpl_connect("motion_notify_event", self.on_hover)

    def build_controls(self):
        self._build_color_limit_panel()
        self._build_action_buttons()
        self._build_simulation_panel()
        self._build_sensor_panel()
    
    def _build_color_limit_panel(self):
        self.temp_minmax_control = tk.Frame(self.control_frame, bg="green")
        self.temp_minmax_control.grid(row=0, column=0, sticky="nsew")

        self.temp_minmax_control.grid_rowconfigure(0, weight=1)

        self.temp_minmax_control.grid_columnconfigure(0, weight=1)
        self.temp_minmax_control.grid_columnconfigure(1, weight=1)
        self.temp_minmax_control.grid_columnconfigure(2, weight=1)
        self.temp_minmax_control.grid_columnconfigure(3, weight=1)
        self.temp_minmax_control.grid_columnconfigure(4, weight=1)
        self.temp_minmax_control.grid_columnconfigure(5, weight=1)
        self.temp_minmax_control.grid_columnconfigure(6, weight=1)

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
        smooth_btn = tk.Button(self.control_frame, text="Smooth", command=self.smooth_grid)
        smooth_btn.grid(row=1, column=0, sticky="nsew", padx=5, pady=5)

        random_btn = tk.Button(self.control_frame, text="Randomize", command=self.randomize_grid)
        random_btn.grid(row=2, column=0, sticky="nsew", padx=5, pady=5)

        self.clear_button = tk.Button(self.control_frame, text="Clear Grid", command=self.clear_grid)
        self.clear_button.grid(row=3, column=0, sticky="nsew", padx=5, pady=5)

        reset_btn = tk.Button(self.control_frame, text="Reset Sensors", command=self.reset_sensors)
        reset_btn.grid(row=4, column=0, sticky="nsew", padx=5, pady=5)

    def _build_simulation_panel(self):
        self.run_checkbox_var = tk.BooleanVar()
        self.run_checkbox_var.set(False)

        sim_frame = tk.LabelFrame(self.control_frame, text="Simulation")
        sim_frame.grid(row=0, column=1, rowspan=5, sticky="nsew", padx=5, pady=5)

        sim_frame.grid_rowconfigure(0, weight=1)
        sim_frame.grid_rowconfigure(1, weight=1)
        sim_frame.grid_rowconfigure(2, weight=1)
        sim_frame.grid_rowconfigure(3, weight=1)
        sim_frame.grid_rowconfigure(4, weight=1)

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

        run_btn = tk.Button(sim_frame, text="Run", command=self.run_simulation)
        run_btn.grid(row=2, column=0, columnspan=2, pady=5, padx=5, sticky="nsew")

        self.run_checkbox = tk.Checkbutton(sim_frame, text="Run Constantly?", variable=self.run_checkbox_var, command=self.run_simulation)
        self.run_checkbox.grid(row=3, column=0, columnspan=2, sticky="nsew")

        self.iteration_count = tk.Label(sim_frame, text=(f"Total Iterations: {self.total_iter}"), bg="white")
        self.iteration_count.grid(row=4, column=0, columnspan=2, padx=5, pady=5, sticky="nsew")

    def _build_sensor_panel(self):
        # sensor_frame houses the control sensor panel and the label and apply button
        # sensor_panel is the control sensor panel and only contains sensors and temperatures
        self.sensor_temp_label = tk.Label(self.sensor_frame, text="Sensor Temperatures", font=("Arial", 12, "bold")).grid(row=0, column=0, pady=5, padx=5)
        self.sensor_entries = {}

        self.apply_sensor_button = tk.Button(self.sensor_frame, text="Apply Sensor Temps", command=self.apply_sensor_temps)
        self.apply_sensor_button.grid(row=1, column=0, pady=5)

        self.sensor_panel = tk.Frame(self.sensor_frame)
        self.sensor_panel.grid(row=2, column=0, pady=10, sticky="n")
    
    def on_hover(self, event):
        if event.xdata is None or event.ydata is None:
            return
        i = int(round(event.ydata))
        j = int(round(event.xdata))
        if (0 <= i < self.rows and 0 <= j < self.cols): # Only react inside the heatmap axes
            temp = self.grid[i,j]
            # Update a label with temperature
            self.hover_label.config(text=f"Row {i}, Col {j}: {temp:.2f}°C")

    def update_all(self):
        self.update_iterations()
        self.update_heatmap()
        self.update_sensor_panel()

    def update_sensor_panel(self):
        # Clear old widgets
        for widget in self.sensor_panel.winfo_children():
            widget.destroy()
        self.sensor_entries.clear()

        # Re-populate with current sensors
        sensor_positions = np.argwhere(self.sensor_mask)
        for (i, j) in sensor_positions:
            frame = tk.Frame(self.sensor_panel)
            frame.pack(pady=2, anchor="w")

            tk.Label(frame, text=f"({i},{j})").pack(side="left", padx=5)
            entry = tk.Entry(frame, width=6)
            entry.insert(0, f"{self.grid[i,j]:.1f}")
            entry.pack(side="left")
            self.sensor_entries[(i,j)] = entry

    def apply_sensor_temps(self):
        for (i, j), entry in self.sensor_entries.items():
            try:
                val = float(entry.get())
                self.grid[i,j] = val
            except ValueError:
                print(f"Invalid input for sensor ({i},{j})")
        self.update_heatmap()
    
    def update_iterations(self):
        self.iteration_count.config(text=f"Iterations: {self.total_iter}")

    def update_heatmap(self):
        # Example: randomize grid values
        self.im.set_data(self.grid)
        ys, xs = np.where(self.sensor_mask)
        if len(xs) > 0:
            self.sensor_scatter.set_offsets(np.c_[xs, ys])
        else:
            self.sensor_scatter.set_offsets(np.empty((0, 2)))
        self.canvas.draw()

    # Update colormap limits
    def apply_clim(self):
        try:
            new_min = float(self.min_entry.get())
            new_max = float(self.max_entry.get())
            self.im.set_clim(vmin=new_min, vmax=new_max)
            self.canvas.draw()
        except ValueError:
            print("Please enter valid numbers.")

    # Apply interpolation after selecting method
    def apply_interpolation(self, *args):
        new_method = self.interpolation_var.get()
        self.im.set_interpolation(new_method)
        self.canvas.draw()

    # Randomize grid values
    def randomize_grid(self):
        # Randomize only non-sensor cells
        self.grid[~self.sensor_mask] = np.random.rand(np.sum(~self.sensor_mask)) * 100
        self.total_iter = 0
        self.update_iterations()
        self.update_heatmap()

    # Smooth grid using numpy vectorization
    def smooth_grid(self):
        # Create empty arrays filled with NaNs for our directional shifts
        up = np.full_like(self.grid, np.nan)
        down = np.full_like(self.grid, np.nan)
        left = np.full_like(self.grid, np.nan)
        right = np.full_like(self.grid, np.nan)

        # Shift the grid in each direction using slicing
        up[1:, :] = self.grid[:-1, :]       # Shift down (simulates looking up)
        down[:-1, :] = self.grid[1:, :]     # Shift up (simulates looking down)
        left[:, 1:] = self.grid[:, :-1]     # Shift right (simulates looking left)
        right[:, :-1] = self.grid[:, 1:]    # Shift left (simulates looking right)

        # Stack the center and all shifted grids into a 3D array
        stacked_grids = np.stack([self.grid, up, down, left, right])

        # Calculate the mean across the depth (axis=0), ignoring NaNs
        new_grid = np.nanmean(stacked_grids, axis=0)

        # Re-apply the sensor values so they aren't overwritten by the smoothing
        new_grid[self.sensor_mask] = self.grid[self.sensor_mask]

        self.grid = new_grid
        self.total_iter += 1
        self.update_iterations()
        self.update_heatmap()
    
    # Clear the whole grid, except for points with sensors
    def clear_grid(self):
        self.grid[~self.sensor_mask] = np.nan
        self.total_iter = 0
        self.update_iterations()
        self.update_heatmap()

    # Reset the sensor mask
    def reset_sensors(self):
        self.sensor_mask[:, :] = False  # assuming you have a boolean array like sensor_mask
        self.update_heatmap()
        self.update_sensor_panel()

    def place_sensor(self, event):
        if event.xdata is None or event.ydata is None:
            return
        i = int(round(event.ydata))
        j = int(round(event.xdata))
        if (0 <= i < self.rows and 0 <= j < self.cols):
            self.sensor_mask[i,j] = not self.sensor_mask[i,j]
            self.update_heatmap()
            self.update_sensor_panel()

    # ---------------- Simulation ----------------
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
        self.step_simulation()

    def step_simulation(self):
        try:
            self.delay = int(self.delay_entry.get())
        except ValueError:
            print("Invalid delay value\n")
            print("Delay set to 200 ms")
            delay = 200 # Default delay is entry is bad
            return
        
        is_constant_run=self.run_checkbox_var.get()

        if self.current_iter < self.iterations or is_constant_run:
            self.is_sim_running = True
            self.smooth_grid()  # one step
            self.current_iter += 1
            self.root.after(self.delay, self.step_simulation)
        else:
            self.is_sim_running = False

HeatmapGUI()