import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
import os

plt.rcParams['font.sans-serif'] = ['Arial', 'Microsoft JhengHei', 'SimHei']
plt.rcParams['axes.unicode_minus'] = False

class TouchpadAnalyzerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("RawTP Log Analyzer (v6.1 - Data on Top)")
        self.root.geometry("1500x1000")

        self.loaded_files = []

        # --- 1. 頂部控制區 ---
        control_frame = tk.Frame(root, pady=10, bg="#f0f0f0", relief=tk.RAISED, borderwidth=1)
        control_frame.pack(fill=tk.X, padx=0, pady=0)

        file_frame = tk.Frame(control_frame, bg="#f0f0f0")
        file_frame.pack(side=tk.LEFT, padx=10)

        tk.Label(file_frame, text="Loaded Files:", bg="#f0f0f0", font=("Arial", 10)).pack(side=tk.LEFT)
        
        self.file_combo = ttk.Combobox(file_frame, width=60, state="readonly")
        self.file_combo.pack(side=tk.LEFT, padx=5)
        self.file_combo.bind("<<ComboboxSelected>>", self.on_combo_select)

        btn_browse = tk.Button(file_frame, text="Browse Files...", command=self.browse_files, width=12)
        btn_browse.pack(side=tk.LEFT, padx=2)

        action_frame = tk.Frame(control_frame, bg="#f0f0f0")
        action_frame.pack(side=tk.RIGHT, padx=15)

        btn_export = tk.Button(action_frame, text="Batch Export Images", command=self.batch_export, 
                               bg="#28a745", fg="white", font=("Arial", 10, "bold"), width=18)
        btn_export.pack(side=tk.RIGHT, padx=5)

        # --- 2. 垂直分割檢視區 (上數據表、下圖表) ---
        self.paned_window = tk.PanedWindow(root, orient=tk.VERTICAL)
        self.paned_window.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # 上方：事件詳細數據表 (原為下方)
        self.data_frame = tk.Frame(self.paned_window)
        self.paned_window.add(self.data_frame, minsize=200, stretch="never")
        
        # 下方：圖表區 (原為上方)
        self.plot_frame = tk.Frame(self.paned_window)
        self.paned_window.add(self.plot_frame, minsize=500, stretch="always")
        
        self.canvas = None
        self.tree = None
        self.setup_treeview()

    def setup_treeview(self):
        lbl = tk.Label(self.data_frame, text="Land/Lift Events Detail", font=("Arial", 12, "bold"))
        lbl.pack(pady=5)

        columns = ("ID", "Start Time", "Duration (s)", "Pos X", "Pos Y", "Sample Count")
        self.tree = ttk.Treeview(self.data_frame, columns=columns, show="headings", height=8)
        
        self.tree.heading("ID", text="#")
        self.tree.column("ID", width=40, anchor="center")
        self.tree.heading("Start Time", text="Start Time")
        self.tree.column("Start Time", width=150, anchor="center")
        self.tree.heading("Duration (s)", text="Duration (s)")
        self.tree.column("Duration (s)", width=100, anchor="e")
        self.tree.heading("Pos X", text="Avg X")
        self.tree.column("Pos X", width=80, anchor="center")
        self.tree.heading("Pos Y", text="Avg Y")
        self.tree.column("Pos Y", width=80, anchor="center")
        self.tree.heading("Sample Count", text="Samples")
        self.tree.column("Sample Count", width=80, anchor="center")

        style = ttk.Style()
        style.configure("Treeview", font=('Arial', 10), rowheight=25)
        style.configure("Treeview.Heading", font=('Arial', 10, 'bold'))

        scrollbar = ttk.Scrollbar(self.data_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscroll=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

    def browse_files(self):
        filenames = filedialog.askopenfilenames(
            filetypes=[("CSV Files", "*.csv"), ("All Files", "*.*")]
        )
        if filenames:
            self.loaded_files = list(filenames)
            self.file_combo['values'] = self.loaded_files
            self.file_combo.current(0)
            self.run_analysis(self.loaded_files[0])

    def on_combo_select(self, event):
        selected_file = self.file_combo.get()
        if selected_file:
            self.run_analysis(selected_file)

    def run_analysis(self, file_path):
        if not file_path or not os.path.exists(file_path):
            return

        try:
            for widget in self.plot_frame.winfo_children():
                widget.destroy()
            for item in self.tree.get_children():
                self.tree.delete(item)

            df = self.load_and_process_data(file_path)

            fig, events = self.generate_unified_figure(df)
            self.draw_figure(fig, self.plot_frame)

            for ev in events:
                self.tree.insert("", tk.END, values=(
                    ev['id'], ev['start'], f"{ev['duration']:.4f}", f"{ev['x']:.0f}", f"{ev['y']:.0f}", ev['count']
                ))

        except Exception as e:
            messagebox.showerror("Analysis Error", f"Failed to analyze {os.path.basename(file_path)}:\n{str(e)}")

    def batch_export(self):
        if not self.loaded_files:
            messagebox.showwarning("Warning", "No files loaded. Please browse files first.")
            return

        export_dir = filedialog.askdirectory(title="Select Folder to Save Images")
        if not export_dir:
            return

        success_count = 0
        for file_path in self.loaded_files:
            try:
                df = self.load_and_process_data(file_path)
                base_name = os.path.splitext(os.path.basename(file_path))[0]
                
                fig, _ = self.generate_unified_figure(df)
                fig.savefig(os.path.join(export_dir, f"{base_name}_UnifiedAnalysis.png"), bbox_inches='tight')
                plt.close(fig)
                success_count += 1
            except Exception as e:
                print(f"Error exporting {file_path}: {e}")
                
        messagebox.showinfo("Export Complete", f"Successfully exported {success_count} unified images to:\n{export_dir}")

    def load_and_process_data(self, file_path):
        df = pd.read_csv(file_path)
        if 'Timestamp' in df.columns:
            df['Timestamp_clean'] = df['Timestamp'].apply(lambda x: str(x).split(': "')[0])
            df['Timestamp_dt'] = pd.to_datetime(df['Timestamp_clean'], errors='coerce')
        df['Excel_Row'] = df.index + 2
        return df

    def draw_figure(self, fig, parent_frame):
        canvas = FigureCanvasTkAgg(fig, master=parent_frame)
        canvas.draw()
        toolbar = NavigationToolbar2Tk(canvas, parent_frame)
        toolbar.update()
        canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    def generate_unified_figure(self, df):
        fig = plt.figure(figsize=(16, 8), dpi=100)
        gs = fig.add_gridspec(2, 3)
        events_list = []

        if 'Landing' in df.columns and 'Timestamp_dt' in df.columns:
            df['Landing_Change'] = df['Landing'].ne(df['Landing'].shift()).cumsum()
            event_id_counter = 1
            for group_id, group_data in df.groupby('Landing_Change'):
                if group_data['Landing'].iloc[0] == True:
                    start_t = group_data['Timestamp_dt'].min()
                    end_t = group_data['Timestamp_dt'].max()
                    events_list.append({
                        'id': event_id_counter, 
                        'start': start_t.strftime('%H:%M:%S.%f')[:-3], 
                        'duration': (end_t - start_t).total_seconds(), 
                        'x': group_data['X'].mean() if 'X' in group_data.columns else 0, 
                        'y': group_data['Y'].mean() if 'Y' in group_data.columns else 0,
                        'count': len(group_data)
                    })
                    event_id_counter += 1

        ax1 = fig.add_subplot(gs[0, 0])
        if 'X' in df.columns and 'Y' in df.columns:
            land_data = df[df['Landing'] == True] if 'Landing' in df.columns else df
            ax1.scatter(land_data['X'], land_data['Y'], c=land_data.get('Landing_Change', 0), cmap='tab10', s=10, alpha=0.5)
            for ev in events_list:
                ax1.text(ev['x'], ev['y'], str(ev['id']), fontsize=12, fontweight='bold', color='red', 
                         bbox=dict(facecolor='white', alpha=0.7, edgecolor='none', pad=1))
            ax1.invert_yaxis()
            ax1.set_title('Physical Trajectory & Event IDs')
            ax1.set_xlabel('Sensor X')
            ax1.set_ylabel('Sensor Y')

        ax2 = fig.add_subplot(gs[0, 1])
        if 'Cursor X' in df.columns and 'Cursor Y' in df.columns:
            ax2.scatter(df['Cursor X'], df['Cursor Y'], color='orange', s=15, alpha=0.6)
            ax2.invert_yaxis()
            ax2.set_title('Screen Cursor Trajectory')
            ax2.set_xlabel('Cursor X')
            ax2.set_ylabel('Cursor Y')

        ax3 = fig.add_subplot(gs[0, 2])
        if events_list:
            ids = [e['id'] for e in events_list]
            durs = [e['duration'] for e in events_list]
            bars = ax3.bar(ids, durs, color='skyblue', edgecolor='navy')
            ax3.set_title('Duration per Event')
            ax3.set_xlabel('Event ID')
            ax3.set_ylabel('Seconds')
            ax3.set_xticks(ids)
            for bar in bars:
                height = bar.get_height()
                ax3.text(bar.get_x() + bar.get_width()/2., height, f'{height:.1f}s', ha='center', va='bottom', fontsize=9)

        ax4 = fig.add_subplot(gs[1, 0:2])
        if 'Report Rate' in df.columns:
            ax4.plot(df['Excel_Row'], df['Report Rate'], marker='.', linestyle='-', color='green', markersize=2)
            ax4.set_title('Report Rate Stability')
            ax4.set_xlabel('Excel Row Number')
            ax4.set_ylabel('Hz')
            ax4.grid(True)

        ax5 = fig.add_subplot(gs[1, 2])
        if 'Scan Time Delta' in df.columns:
            total_count = len(df)
            counts = df['Scan Time Delta'].value_counts()
            threshold = 0.02 * total_count
            main_data = counts[counts >= threshold]
            small_data = counts[counts < threshold]
            if not small_data.empty:
                main_data['Others'] = small_data.sum()
            
            wedges, texts, autotexts = ax5.pie(main_data.values, labels=None, autopct=lambda pct: f'{pct:.1f}%' if pct > 5 else '', startangle=90, colors=sns.color_palette('pastel'))
            ax5.set_title('Scan Time Delta Dist.')

            legend_labels = [f"{lbl} : {val} ({(val/total_count)*100:.1f}%)" for lbl, val in zip(main_data.index, main_data.values)]
            ax5.legend(wedges, legend_labels, loc="upper center", bbox_to_anchor=(0.5, -0.05), fontsize='small', ncol=2)
            ax5.text(1.0, -0.05, f'Total: {total_count}', transform=ax5.transAxes, ha='right', fontsize=10, fontweight='bold')

        fig.tight_layout()
        return fig, events_list

if __name__ == "__main__":
    root = tk.Tk()
    app = TouchpadAnalyzerApp(root)
    root.mainloop()