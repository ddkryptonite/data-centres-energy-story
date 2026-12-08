"""Retry queued notifications without rerunning the database load."""
import argparse
from pathlib import Path
from webhook import retry_pending

if __name__=='__main__':
 p=argparse.ArgumentParser()
 p.add_argument('--env-file',type=Path,required=True)
 p.add_argument('--state',type=Path,default=Path(__file__).resolve().parents[1]/'state')
 a=p.parse_args()
 results=retry_pending(a.state,a.env_file)
 print(f'Processed {len(results)} pending events.')
 for result in results:print(result)
