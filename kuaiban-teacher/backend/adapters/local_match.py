"""Normalize classroom questions before approved-only BM25 retrieval."""
import re
from difflib import get_close_matches

def clean(q):
    q = re.sub(r"[\W_]+", "", q.lower())
    return re.sub("节子板|小快板|节子|小版|小坂", "小板", q).replace("大版","大板").replace("大坂","大板")

def resolve(question, history, items):
    q = clean(question)
    prev = clean(history[-1]) if history else ""
    inherited = False
    if prev and re.fullmatch("(?:刚才那个|刚才的)?再讲一遍|继续|再说一次|好|它呢", q):
        q, inherited = prev, True
    elif prev and re.fullmatch("(那|那么)?(它|这个)?(有几片|有多少片|几块|几片|怎么动|怎么组成的)(呢|啊)?", q):
        boards = set(re.findall("小板|大板",prev))
        if len(boards)==1:
            q, inherited = boards.pop()+q, True
    elif prev and re.fullmatch("那?(小板|大板)呢",q):
        if re.search("几|多少|数量",prev):
            q, inherited = q+"几片", True
        elif re.search("动作|怎么动",prev):
            q, inherited = q+"动作", True
        elif re.search("结构|组成",prev):
            q, inherited = q+"结构", True
    miss = ("", None, inherited, "")
    for item in items:
        if item.get("questions") and q in {clean(v) for v in item["questions"]}:
            if item["source_status"] != "approved":
                return miss
            return item["title"], item["id"], inherited, ""
    if not q or re.search("天气|价格|多少钱|几岁|出生|年代|非遗等级|师承|发明|哪年|股票|产地|多重|多长|尺寸|颜色|材料|材质",q):
        return miss
    for item in items:
        if item["source_status"] != "approved" and q in [clean(x) for x in [item["title"],*item.get("questions",[])]]:
            return miss
    boards = set(re.findall("小板|大板",q))
    if len(boards)==1:
        board = boards.pop()
        prefix = "kb_xiaoban" if board=="小板" else "kb_daban"
        if re.search("几片|几块|多少片|多少块|多少(个)?竹?板|数量|几扇|多少扇",q):
            count = "小板一共五片。" if board=="小板" else "大板一共两片。"
            return board+"结构", prefix+"_structure_001", inherited, count
        if re.search("组成|构成|结构|部分|包括",q):
            return board+"结构", prefix+"_structure_001", inherited, ""
        if re.search("动作|怎么动|运动过程",q):
            return board+"动作循环", prefix+"_action_001", inherited, ""
    titles = [clean(x["title"]) for x in items if x["source_status"]=="approved"]
    close = get_close_matches(q,titles,n=1,cutoff=0.74) if len(q)>=4 else []
    return (close[0] if close else q), None, inherited, ""
