import re,sys
from pathlib import Path
pat=re.compile(r'^<<<<<<< [^\n]*\n(.*?)(?:^\|\|\|\|\|\|\| [^\n]*\n(.*?))?^=======\n(.*?)^>>>>>>> [^\n]*\n?',re.M|re.S)
def resolve(path, choices):
 p=Path('merge070')/path
 s=p.read_text(encoding="utf-8")
 matches=list(pat.finditer(s))
 if len(matches)!=len(choices):raise ValueError((path,len(matches),len(choices)))
 i=iter(choices)
 def select(m):
  choice=next(i)
  if choice=='o':return m[1]
  if choice=='t':return m[3]
  if choice=='+':return m[1]+'\n'+m[3]
  if choice=='?':return m[0]
  return choice
 p.write_text(pat.sub(select,s), encoding="utf-8", newline="\n")
def show(path,n=None):
 s=(Path('merge070')/path).read_text(encoding="utf-8")
 for i,m in enumerate(pat.finditer(s)):
  if n is None or i==n:print(f'=== {path} [{i}] ===\n{m[0]}')
if __name__=='__main__':
 show(sys.argv[1],int(sys.argv[2]) if len(sys.argv)>2 else None)
