"""Fail closed on missing core translations, duplicate IDs and unsafe formatting."""
import ast
import json
import sys
import re
from pathlib import Path
from string import Formatter

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
import i18n

if not __debug__:
    raise RuntimeError("Catalog checks require Python assertions enabled")

def unique(pairs):
    assert len(dict(pairs))==len(pairs),"Duplicate message ID"
    return dict(pairs)


def placeholders(text):
    assert isinstance(text,str) and text.strip()
    names=[]
    for _,name,spec,conversion in Formatter().parse(text):
        if name is not None:
            assert name.isidentifier() and not spec and not conversion
            names.append(name)
    return sorted(names),text.count("%d")


def check():
    ref=i18n.english
    for code in i18n.NAMES:
        messages=json.loads((i18n.BASE/(code+'.json')).read_text('utf8'),object_pairs_hook=unique)
        if code in ('en-US','zh-CN'):
            assert messages.keys()==ref.keys(),code
        else:
            assert {'language','settings','switch','preview','unknown','cancel','save'}<=messages.keys()
        for key,text in messages.items():
            peer="models.other" if key in ('models.few','models.many') else key
            assert placeholders(text)==placeholders(ref[peer]),(key,code)
        print(code,len(ref.keys() & messages.keys()),"/",len(ref))
    for path in (ROOT/'src').glob('*.py'):
        tree=ast.parse(path.read_text('utf8'))
        for node in ast.walk(tree):
            if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id=="tr" and isinstance(node.args[0],ast.Constant):
                key=node.args[0].value
                assert key in ref and placeholders(ref[key])[0]==sorted(k.arg for k in node.keywords),(path.name,key)
            if isinstance(node,ast.Constant) and isinstance(node.value,str) and re.search('[一-龥]',node.value):
                assert path.stem=='i18n' or node.value in ('默认',) or node.value.startswith('(?i)'),(path.name,node.lineno)
    assert not any(re.search('[一-龥]',x) for x in ref.values())


if __name__=='__main__':
    check()
