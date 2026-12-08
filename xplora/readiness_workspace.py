"""Offline readiness presentation of internally generated static reports.

Only trusted HTML from the two report renderers is accepted. User-supplied values
must already be escaped by those renderers. The JSON payload is script-safe.
No analysis is rerun or modified by presentation controls.
"""
from html import escape, unescape
from html.parser import HTMLParser
import json
from importlib.resources import files

VOID={"area","base","br","col","embed","hr","img","input","link","meta","param","source","track","wbr"}


class Node:
    def __init__(self,tag="",attrs=(),children=None):
        self.tag=tag
        self.attrs=dict(attrs)
        self.children=[] if children is None else children

    def html(self):
        if not self.tag:
            return "".join(x.html() if isinstance(x,Node) else x for x in self.children)
        attrs="".join(" "+k+('="'+escape(v,quote=True)+'"' if v is not None else "") for k,v in self.attrs.items())
        return "<"+self.tag+attrs+">"+("" if self.tag in VOID else "".join(x.html() if isinstance(x,Node) else x for x in self.children)+"</"+self.tag+">")

    def text(self):
        return "".join(x.text() if isinstance(x,Node) else unescape(x) for x in self.children)

    def descendants(self,tag):
        for child in self.children:
            if isinstance(child,Node):
                if child.tag==tag:
                    yield child
                yield from child.descendants(tag)


class Parser(HTMLParser):
    def __init__(self,html):
        super().__init__(convert_charrefs=False)
        self.root=Node()
        self.stack=[self.root]
        self.feed(html)
        self.close()

    def handle_starttag(self,tag,attrs):
        node=Node(tag,attrs)
        self.stack[-1].children.append(node)
        if tag not in VOID:
            self.stack.append(node)

    def handle_endtag(self,tag):
        for i in range(len(self.stack)-1,0,-1):
            if self.stack[i].tag==tag:
                del self.stack[i:]
                break

    def handle_startendtag(self,tag,attrs):
        self.handle_starttag(tag,attrs)
        if tag not in VOID:
            self.handle_endtag(tag)

    def handle_data(self,data):
        self.stack[-1].children.append(data)

    def handle_entityref(self,name):
        self.handle_data("&"+name+";")

    def handle_charref(self,name):
        self.handle_data("&#"+name+";")


def _script_json(value):
    return json.dumps(value,ensure_ascii=True,allow_nan=False,separators=(",",":")).replace("<","\\u003c").replace(">","\\u003e").replace("&","\\u0026")


def render_workspace(static_html,*,title,subtitle,metrics,summary,heatmap=None,extra_panels=(),overview=()):
    """Render lazy workspace; preserve full static content for no-script fallback."""
    parser=Parser(static_html)
    main=next(parser.root.descendants("main"))
    css=next(parser.root.descendants("style")).text()
    widgets=[]
    def widget(data):
        index=len(widgets)
        widgets.append(data)
        return '<div class="widget" data-widget="'+str(index)+'"></div>'

    def transform(node):
        if not isinstance(node,Node):
            return node
        if node.tag=="table" and "heat" not in node.attrs.get("class","").split():
            header=next(node.descendants("thead"),None)
            body=next(node.descendants("tbody"),None)
            if header and body:
                columns=[c.text() for c in header.descendants("th")]
                rows=[[c.text() for c in row.children if isinstance(c,Node) and c.tag in ("td","th")] for row in body.descendants("tr")]
                if columns and all(len(r)==len(columns) for r in rows):
                    return widget({"kind":"table","columns":columns,"rows":rows})
        if node.tag=="pre":
            try:
                value=json.loads(node.text())
            except ValueError:
                pass
            else:
                return widget({"kind":"tree","value":value})
        # Old fixed heatmaps are replaced by the interactive full-result selector.
        if heatmap is not None and node.tag=="details" and any("heat" in x.attrs.get("class","").split() for x in node.descendants("table")):
            return ""
        if node.tag=="div" and "scroll" in node.attrs.get("class","").split() and len(list(node.descendants("table")))==1:
            table=next(node.descendants("table"))
            if "heat" not in table.attrs.get("class","").split():
                return transform(table)
        output=[]
        i=0
        while i<len(node.children):
            child=node.children[i]
            group=None
            if isinstance(child,Node):
                if child.tag=="details":
                    group="details"
                elif child.tag=="div" and any(c in child.attrs.get("class","").split() for c in ("bar-row","finding")):
                    group=next(c for c in ("bar-row","finding") if c in child.attrs.get("class","").split())
            if group:
                j=i
                batch=[]
                while j<len(node.children):
                    c=node.children[j]
                    if isinstance(c,str) and not c.strip():
                        j+=1
                        continue
                    if not isinstance(c,Node) or (c.tag!="details" if group=="details" else group not in c.attrs.get("class","").split()):
                        break
                    # Do not create a catalogue of the old correlation heatmaps.
                    if not (group=="details" and heatmap is not None and any("heat" in t.attrs.get("class","").split() for t in c.descendants("table"))):
                        batch.append(c)
                    j+=1
                if group=="details" and len(batch)>1:
                    items=[]
                    for c in batch:
                        label=next(c.descendants("summary"),None)
                        body=[x for x in c.children if not isinstance(x,Node) or x.tag!="summary"]
                        parts=[x.text() for x in label.children if isinstance(x,Node)] if label else []
                        name=parts[0] if parts else label.text() if label else "Details"
                        info=summary.get("fields",{}).get(name)
                        item={"label":name,"meta":" · ".join(parts[1:]),"html":"".join(transform(x) for x in body)}
                        if info is not None:
                            item.update(kind=info["kind"],missing=info["missing_fraction"],distinct=info["distinct"])
                        items.append(item)
                    output.append(widget({"kind":"catalogue","items":items}))
                elif group!="details" and len(batch)>10:
                    output.append(widget({"kind":"list","items":[{"label":c.text(),"html":transform_single(c)} for c in batch]}))
                else:
                    output.extend(transform_single(c) for c in batch)
                i=j
                continue
            output.append(transform(child))
            i+=1
        return Node(node.tag,node.attrs,output).html()

    def transform_single(node):
        if node.tag=="details":
            return Node(node.tag,node.attrs,[transform(c) for c in node.children]).html()
        return Node(node.tag,node.attrs,[transform(c) for c in node.children]).html()

    panels=[]
    def add_panel(node):
        heading=next(node.descendants("h2"),None)
        label=heading.text() if heading else "Report details"
        key=node.attrs.get("id") or "section-"+str(len(panels)+1)
        body=Node("div",children=[c for c in node.children if c is not heading])
        if key=="relationships" and heatmap and heatmap["columns"]:
            matrix=widget({"kind":"heatmap","columns":heatmap["columns"],"methods":heatmap["methods"],"pair_source":"correlations"})
            pairs=widget({"kind":"pairs","source_widget":len(widgets)-1})
            content='<p class="muted">Only computed relationships are available. Change analytical coverage in Python, not in the display.</p>'+widget({"kind":"tabs","tabs":[{"label":"Correlation matrix","html":matrix},{"label":"Pair results","html":pairs}]})
        elif label=="Time-series diagnostics" and summary.get("temporal"):
            content=widget({"kind":"temporal-explorer","data":summary["temporal"]})+transform(body)
        elif key=="columns" and summary.get("fields"):
            content=widget({"kind":"distribution-explorer"})+transform(body)
        elif key=="quality" and summary.get("missingness"):
            content=widget({"kind":"missing-patterns","data":summary["missingness"]})+transform(body)
        elif label=="Principal components" and summary.get("pca"):
            content=widget({"kind":"pca-explorer","data":summary["pca"]})+transform(body)
        elif label=="Subgroup exploration" and summary.get("subgroups"):
            content=widget({"kind":"subgroup","data":summary["subgroups"]})
        else:
            content=transform(body)
        panels.append({"id":key,"label":label,"html":content})
    for child in main.children:
        if not isinstance(child,Node):
            continue
        if child.tag=="section":
            add_panel(child)
        elif child.attrs.get("id")=="advanced":
            for section in child.children:
                if isinstance(section,Node) and section.tag=="section":
                    add_panel(section)
    for panel in extra_panels:
        content=widget({"kind":"table","columns":panel["columns"],"rows":panel["rows"]})
        panels.append({"id":panel["id"],"label":panel["label"],"html":content})
    payload={"title":title,"subtitle":subtitle,"metrics":metrics,"panels":panels,"widgets":widgets,"overview":list(overview)}
    assets=files("xplora").joinpath("readiness_assets")
    style=assets.joinpath("workspace.css").read_text(encoding="utf-8")
    script=assets.joinpath("workspace.js").read_text(encoding="utf-8")
    fallback=main.html()
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; script-src \'unsafe-inline\'; style-src \'unsafe-inline\'; img-src data:; base-uri \'none\'; form-action \'none\'">'
            '<title>'+escape(title)+'</title><style>'+css+"\n"+style+'</style></head><body>'
            '<noscript>'+fallback+'</noscript><div id="workspace" hidden></div>'
            '<script type="application/json" id="report-data">'+_script_json(payload)+'</script><script type="application/json" id="complete-report">'+_script_json(summary)+'</script><script>'+script+'</script></body></html>')

