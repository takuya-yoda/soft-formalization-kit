"""依存の検査：モジュールの一覧から，線（依存）と，依存に関する検査の結果を作る

入口は `analyse(modules)` の 1 つだけである

    from check import depend

    edges, findings = depend.analyse(found.modules)
    edges      線の一覧．1 本が `[前提のモジュール名, それを使うモジュール名]`．
               モジュールの名前の順，その中では前提に書かれた順
    findings   検査の結果（`codes.py` の `Finding`）の一覧

線を引くのは，前提の参照のうち，参照先が在り，自分自身でなく，重複していない物である．
線を引けなかった参照（参照先が無い，自分自身）には，`Premise.missing` に印を付ける
"""
from core import codes


def analyse(modules):
    """このファイルの冒頭を見よ"""
    names = {module.name for module in modules}
    edges, findings = [], []
    for module in modules:
        seen = set()
        for premise in module.premises:
            ref = premise.ref
            if ref is None:
                continue
            if ref == module.name:
                premise.missing = True
                findings.append(codes.PREMISE_SELF.at(module, name=ref))
            elif ref not in names:
                premise.missing = True
                findings.append(codes.PREMISE_UNKNOWN.at(module, name=ref))
            elif ref in seen:
                findings.append(codes.PREMISE_DUPLICATE.at(module, name=ref))
            else:
                seen.add(ref)
                edges.append([ref, module.name])
    findings += _cycles(modules, edges)
    return edges, findings


def _cycles(modules, edges):
    """循環を探す．見つけた循環 1 つにつき，結果を 1 件返す"""
    by_name = {module.name: module for module in modules}
    premises = {module.name: [] for module in modules}
    for source, target in edges:
        premises[target].append(source)
    findings = []
    done = set()  # 前提を全て辿り終えたモジュール
    for start in modules:
        if start.name in done:
            continue
        # 前提を深さ優先で辿る．`path` は今辿っている道，`rest` はその各々の，未だ見ていない前提
        path, rest = [start.name], [iter(premises[start.name])]
        while path:
            name = next(rest[-1], None)
            if name is None:
                done.add(path.pop())
                rest.pop()
            elif name in path:
                # 道の途中に戻った：`name` から今のモジュールまでが循環
                cycle = path[path.index(name) :] + [name]
                shown = " → ".join("`{}`".format(n) for n in reversed(cycle))
                findings.append(codes.DEPENDENCY_CYCLE.at(by_name[name], cycle=shown))
            elif name not in done:
                path.append(name)
                rest.append(iter(premises[name]))
    return findings
