import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import tkinter as tk
from tkinter import ttk

# --- Load statement ---
def load_statement(file_path):
    df = pd.read_csv(file_path, header=None)
    df.columns = ['Date', 'Description', 'Amount', 'Unused', 'Balance']
    df['Amount'] = pd.to_numeric(df['Amount'], errors='coerce').fillna(0)
    df = df[~df['Description'].str.contains('PAYMENT', case=False)]
    df = df[df['Amount'] > 0]
    return df

# --- Categorize transactions ---
FOOD_KEYWORDS = ['restaurant', 'cafe', 'mcdonald', 'burger king', 'starbucks', 'chipotle', 'subway',
                 'tim hortons', 'pizza', 'sushi', 'kfc', 'popeyes', 'dominos', 'macs conv', 'jtown', 'bourbon', 'felix']
TRANSPORT_KEYWORDS = ['uber', 'lyft', 'taxi', 'bus', 'train', 'metro']
GROCERY_KEYWORDS = ['walmart', 'grocery', 'supermarket', 'costco', 'loblaws', 'shoppers drug']
ENTERTAINMENT_KEYWORDS = ['netflix', 'spotify', 'cinema', 'theatre', 'concert', 'nintendo']
SHOPPING_KEYWORDS = ['amazon', 'mall', 'store', 'shopping']
HOUSING_KEYWORDS = ['rent', 'apartment', 'mortgage']

def categorize_transaction(description):
    description = str(description).lower()
    if any(word in description for word in TRANSPORT_KEYWORDS):
        return "Transport"
    elif any(word in description for word in GROCERY_KEYWORDS):
        return "Groceries"
    elif any(word in description for word in ENTERTAINMENT_KEYWORDS):
        return "Entertainment"
    elif any(word in description for word in FOOD_KEYWORDS):
        return "Dining"
    elif any(word in description for word in SHOPPING_KEYWORDS):
        return "Shopping"
    elif any(word in description for word in HOUSING_KEYWORDS):
        return "Housing"
    else:
        return "Other"

# --- Summarize ---
def summarize_expenses(df):
    df['Category'] = df['Description'].apply(categorize_transaction)
    summary = df.groupby('Category')['Amount'].sum()
    summary.index = summary.index.astype(str)
    return summary

# --- Expense Analyzer App ---
class ExpenseApp:
    def __init__(self, df, summary):
        self.df = df
        self.summary = summary
        self.labels = summary.index.tolist()
        self.sizes = summary.values
        self.highlighted = None

        self.root = tk.Tk()
        self.root.title("Expense Analyzer")
        self.root.geometry("1000x800")

        # --- Chart frame ---
        self.chart_frame = tk.Frame(self.root)
        self.chart_frame.pack(side=tk.TOP, fill=tk.BOTH, expand=True)

        self.fig, self.ax = plt.subplots()
        self.colors = plt.cm.tab20.colors[:len(self.labels)]
        self.wedges, _ = self.ax.pie(
            self.sizes,
            labels=self.labels,
            startangle=90,
            colors=self.colors,
            wedgeprops=dict(width=0.8, edgecolor='white')
        )
        self.ax.set_title("Expenses by Category")
        plt.tight_layout()

        self.canvas = FigureCanvasTkAgg(self.fig, master=self.chart_frame)
        self.canvas_widget = self.canvas.get_tk_widget()
        self.canvas_widget.pack(fill=tk.BOTH, expand=True)
        self.canvas.draw()

        self.canvas.mpl_connect("motion_notify_event", self.on_hover)

        # --- Info label ---
        self.info_label = tk.Label(self.root, text="Hover over a wedge to see details", font=("Arial", 12, "bold"))
        self.info_label.pack(pady=5)

        # --- Tooltip with wrapped text ---
        self.tooltip = tk.Label(
            self.root,
            text="",
            bg="yellow",
            fg="black",
            font=("Arial", 10, "bold"),
            bd=1,
            relief=tk.SOLID,
            justify=tk.LEFT,
            wraplength=250  # wrap long tips to multiple lines
        )
        self.tooltip.place_forget()

        # --- Table frame ---
        self.table_frame = tk.Frame(self.root)
        self.table_frame.pack(side=tk.BOTTOM, fill=tk.BOTH, expand=True)

        self.tree = ttk.Treeview(self.table_frame, columns=('Date','Description','Amount'), show='headings')
        for col in ('Date','Description','Amount'):
            self.tree.heading(col, text=col)
            self.tree.column(col, width=200)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.scrollbar = ttk.Scrollbar(self.table_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.tree.configure(yscrollcommand=self.scrollbar.set)

    # --- Hover handler with tips in tooltip ---
    def on_hover(self, event):
        if event.inaxes != self.ax:
            self.tooltip.place_forget()
            if self.highlighted is not None:
                self.clear_highlight()
            self.clear_table()
            self.info_label.config(text="Hover over a wedge to see details")
            self.canvas.draw_idle()
            return

        found = False
        for i, wedge in enumerate(self.wedges):
            contains, _ = wedge.contains(event)
            if contains:
                found = True
                if self.highlighted != i:
                    self.clear_highlight()
                    wedge.set_edgecolor("black")
                    wedge.set_linewidth(2)
                    self.highlighted = i
                    self.canvas.draw_idle()

                category = self.labels[i]
                total = float(self.summary.loc[category])
                tip_text = self.generate_tip(category)
                
                # Show amount + tip in tooltip
                self.tooltip.config(text=f"{category}: ${total:.2f}\n{tip_text}")

                canvas_widget = self.canvas.get_tk_widget()
                x_root = canvas_widget.winfo_rootx() + event.x
                y_root = canvas_widget.winfo_rooty() + (canvas_widget.winfo_height() - event.y)
                self.tooltip.place(x=x_root - self.root.winfo_rootx() + 15,
                                   y=y_root - self.root.winfo_rooty() + 15)

                self.show_details(category)
                break

        if not found:
            if self.highlighted is not None:
                self.clear_highlight()
            self.tooltip.place_forget()
            self.clear_table()
            self.info_label.config(text="Hover over a wedge to see details")
            self.canvas.draw_idle()

    # --- Generate smart tips ---
    def generate_tip(self, category):
        tips = {
            "Dining": "Consider cooking at home more often to save money on dining out.",
            "Transport": "Use public transport, bike, or walk instead of rideshares when possible.",
            "Groceries": "Plan meals, buy in bulk, and shop sales to reduce grocery costs.",
            "Entertainment": "Review subscriptions and choose cheaper or free entertainment options.",
            "Shopping": "Avoid impulse purchases and focus on essential items.",
            "Housing": "Compare rent options, reduce utility usage, and negotiate bills when possible.",
            "Other": "Review these expenses and identify areas to cut back."
        }

        total_spent = self.summary.sum()
        cat_spent = self.summary.get(category, 0)
        pct = (cat_spent / total_spent * 100) if total_spent > 0 else 0

        if pct > 40:
            extra = " This category is over 40% of your total spending this month. Consider cutting back."
        elif pct > 20:
            extra = " This category is a significant part of your spending. Keep an eye on it."
        else:
            extra = ""

        return tips.get(category, "Track your spending to find savings opportunities.") + extra

    # --- Update info + table ---
    def show_details(self, category):
        try:
            total = float(self.summary.loc[category])
            self.info_label.config(text=f"{category}: ${total:.2f} spent")
        except KeyError:
            self.info_label.config(text=f"{category}: (no data)")
        self.info_label.update_idletasks()

        cat_df = self.df[self.df['Category'] == category][['Date','Description','Amount']]
        self.clear_table()
        for _, row in cat_df.iterrows():
            self.tree.insert('', tk.END, values=(row['Date'], row['Description'], row['Amount']))
        self.tree.update_idletasks()

    def clear_table(self):
        for row in self.tree.get_children():
            self.tree.delete(row)

    def clear_highlight(self):
        if self.highlighted is not None:
            self.wedges[self.highlighted].set_edgecolor("white")
            self.wedges[self.highlighted].set_linewidth(1)
            self.highlighted = None

    def run(self):
        self.root.mainloop()

# --- Main ---
def analyze_statement(file_path):
    df = load_statement(file_path)
    summary = summarize_expenses(df)
    app = ExpenseApp(df, summary)
    app.run()

# Example usage:
# analyze_statement("accountactivity.csv")

analyze_statement("accountactivity (1).csv")