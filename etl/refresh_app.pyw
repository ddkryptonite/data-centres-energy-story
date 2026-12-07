"""Desktop file picker for the manually triggered IEA ETL."""
import os,sys,threading,queue,json
from pathlib import Path
import tkinter as tk
from tkinter import ttk,filedialog,messagebox

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'src'))
from refresh import refresh

def main():
 app=tk.Tk();app.title('Data Engines | Refresh IEA energy data');app.geometry('760x590');app.minsize(650,520)
 style=ttk.Style(app);style.theme_use('clam');style.configure('TLabel',font=('Segoe UI',10));style.configure('TButton',font=('Segoe UI',10),padding=8)
 frame=ttk.Frame(app,padding=24);frame.pack(fill='both',expand=True)
 ttk.Label(frame,text='Refresh the energy project',font=('Segoe UI',19,'bold')).pack(anchor='w')
 ttk.Label(frame,text='Download an IEA workbook, then validate and load it into Supabase.\nThe published story keeps its reviewed edition until you choose to update it.',wraplength=680).pack(anchor='w',pady=(10,20))
 source=tk.StringVar();edition=tk.StringVar(value='IEA Energy and AI 2025 annex')
 env=tk.StringVar(value=str(ROOT.parent/'.env'))
 state=ROOT/'state';events=queue.Queue()
 def field(label,var,browse=None):
  ttk.Label(frame,text=label).pack(anchor='w',pady=(9,4))
  row=ttk.Frame(frame);row.pack(fill='x');ttk.Entry(row,textvariable=var).pack(side='left',fill='x',expand=True)
  if browse:ttk.Button(row,text='Browse…',command=browse).pack(side='right',padx=(10,0))
 def choose_source():
  path=filedialog.askopenfilename(title='Select downloaded IEA workbook',filetypes=[('Excel workbook','*.xlsx')])
  if path:source.set(path)
 def choose_env():
  path=filedialog.askopenfilename(title='Select the private Supabase .env file',filetypes=[('Environment files','*.env'),('All files','*')])
  if path:env.set(path)
 field('Downloaded workbook (.xlsx)',source,choose_source)
 field('Edition / release label (check the source before changing)',edition)
 field('Private Supabase configuration file (key values are never displayed)',env,choose_env)
 status=tk.StringVar(value='Ready. No data has been changed.')
 ttk.Label(frame,textvariable=status,wraplength=680).pack(anchor='w',pady=(22,8))
 bar=ttk.Progressbar(frame,mode='indeterminate');bar.pack(fill='x',pady=(0,12))
 def worker(args):
  try:events.put(('done',refresh(*args,progress=lambda msg:events.put(('status',msg)))))
  except Exception as exc:events.put(('error',str(exc)))
 def start():
  if not Path(source.get()).is_file():messagebox.showerror('Choose a workbook','Select the downloaded .xlsx file first.');return
  if not Path(env.get()).is_file():messagebox.showerror('Configuration missing','Choose your private Supabase .env file.');return
  button.configure(state='disabled');bar.start(12)
  threading.Thread(target=worker,args=((source.get(),edition.get(),env.get(),state),),daemon=True).start()
 button=ttk.Button(frame,text='Validate & load',command=start);button.pack(anchor='w')
 def poll():
  try:
   while True:
    kind,value=events.get_nowait()
    if kind=='status':status.set(value)
    else:
     bar.stop();button.configure(state='normal')
     if kind=='done':
      status.set(f"Verified {value['remote_rows']} records. Added {value['row_count_increase']} records. Source warnings: {value['source_warnings']}. Story edition unchanged.")
      messagebox.showinfo('Refresh verified','The database load is verified.\n\nReview the new edition before asking Codex to switch the published story.\n\nRun details are saved in the state folder.')
     else:status.set('Refresh failed. Review the error before retrying.');messagebox.showerror('Refresh failed',value)
  except queue.Empty:pass
  app.after(120,poll)
 ttk.Button(frame,text='Open run history',command=lambda:(state.mkdir(exist_ok=True),os.startfile(str(state)))).pack(anchor='w',pady=(10,0))
 ttk.Label(frame,text='Source structure changes stop validation rather than silently loading mislabelled data.',wraplength=680).pack(anchor='w',pady=(18,0))
 poll();app.mainloop()

if __name__=='__main__':main()

