from pathlib import Path
import re

def read_commands(path):
    text=Path(path).read_text(encoding='utf-8-sig')
    commands=[(number,line.strip()) for number,line in enumerate(text.splitlines(),1) if line.strip()]
    for number,line in commands:
        if line.startswith(('===','#','//')) or re.match(r'^[0-9]+[.][0-9]+ *[|]',line):
            raise ValueError(f'Line {number}: setup takes plain commands only.')
        if any(ord(c)<32 for c in line):
            raise ValueError(f'Line {number} contains a control character. Use one plain command per line.')
    if not commands: raise ValueError('The text file has no commands.')
    return commands

def parse_groups(path):
    groups=[]; current=None; expected=0; group_number=0
    for source_line,raw in enumerate(Path(path).read_text(encoding='utf-8-sig').splitlines(),1):
        text=raw.strip()
        if not text: continue
        header=re.fullmatch(r'===\s*(\d+)\s*\|\s*([A-Za-z0-9_]+)\s*\|\s*(\d+)\s+commands?\s*===',text)
        if header:
            if current and len(current['commands'])!=expected: raise ValueError(f"{current['name']}: expected {expected} commands, found {len(current['commands'])}.")
            group_number=int(header[1]); expected=int(header[3])
            if expected<1: raise ValueError(f'Line {source_line}: empty trigger group.')
            current={'name':header[2],'commands':[]}; groups.append(current); continue
        entry=re.fullmatch(r'(\d+)\.(\d+)\s*\|\s*(.+)',text)
        if not current or not entry: raise ValueError(f'Line {source_line}: expected a group header or numbered command.')
        if int(entry[1])!=group_number or int(entry[2])!=len(current['commands'])+1:
            raise ValueError(f'Line {source_line}: command numbering is not consecutive within its trigger.')
        command=entry[3]
        if any(ord(c)<32 for c in command): raise ValueError(f'Line {source_line}: command contains a control character.')
        current['commands'].append(command)
    if not current: raise ValueError('No trigger groups found.')
    if len(current['commands'])!=expected: raise ValueError(f"{current['name']}: expected {expected} commands, found {len(current['commands'])}.")
    names=[g['name'] for g in groups]
    if len(set(names))!=len(names): raise ValueError('Duplicate trigger groups are not supported.')
    return groups


if __name__ == '__main__':
    import argparse
    cli = argparse.ArgumentParser(description="Check RGE text files offline")
    cli.add_argument("kind", choices=["setup", "triggers"])
    cli.add_argument("file", type=Path)
    args = cli.parse_args()
    try:
        if args.kind == "setup":
            print(len(read_commands(args.file)), "setup commands")
        else:
            groups = parse_groups(args.file)
            print(len(groups), "groups,", sum(len(g["commands"]) for g in groups), "rows")
    except (OSError, ValueError) as error:
        cli.error(str(error))
