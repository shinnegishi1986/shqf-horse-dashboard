import streamlit as st
import sqlite3
import os
import bcrypt
import json
from datetime import date, datetime
import pandas as pd
import io

# IMPORTANT:
# For Streamlit Community Cloud, data written to the local disk can be reset
# after redeploy/restart. Use persistent storage for production data if needed.
DB_PATH = "data/horse_checklist_app.db"

# CHECKLIST_REVIEW_ONLY_WIDE_LAYOUT_V1
# RACE_CHECKLIST_AND_REVIEW_WIDE_LAYOUT_V1
st.set_page_config(page_title='Horse Checklist App', layout='wide')


# -------------------------------------------------
# Database
# -------------------------------------------------
# OLDER_DEVICE_LIGHTWEIGHT_RENDERING_V1








# REVIEW_PAGE_SIZE_DEFAULT_STATE_FIX_V1
# RACE_FEATURES_20261114_V2
_RF_UNSET = object()


# RACE_TEMPLATE_VENUE_AND_EDITOR_LOAD_V1

# RACE_BLOG_EDIT_AND_ENTER_TAGS_V1

# RACE_TEMPLATE_EDIT_DELETE_V1

# RACE_BLOG_VISIBLE_LIST_PAGINATION_V1

# CHECKLIST_REVIEW_NEW_REFERENCES_V1

# CHECKLIST_REVIEW_SINGLE_REFERENCE_INPUT_V1

# MONTHLY_PRIZE_COMPARISON_V1

# RACE_TEMPLATE_SINGLE_RACE_NAME_V1

# MONTHLY_TRAINER_AND_TOUCH_CHART_V1


# PRIZE_PERIODS_AND_INLINE_TOUCH_DETAILS_V1

def _mp_dates(year, month, period="Month"):
    from datetime import date

    year, month = int(year), int(month)

    # Validate the selected year/month.
    date(year, month, 1)

    if period == "Annual (calendar year)":
        return (
            date(year, 1, 1),
            date(year + 1, 1, 1),
        )

    spans = {
        "Month": 1,
        "3 months": 3,
        "6 months": 6,
    }

    if period not in spans:
        raise ValueError("Unknown comparison period.")

    index = year * 12 + month - 1

    first_year, first_month = divmod(
        index - spans[period] + 1,
        12,
    )

    next_year, next_month = divmod(
        index + 1,
        12,
    )

    return (
        date(first_year, first_month + 1, 1),
        date(next_year, next_month + 1, 1),
    )


def _mp_bounds(year, month, period="Month"):
    first, end = _mp_dates(
        year,
        month,
        period,
    )

    return first.isoformat(), end.isoformat()


# PRIZE_ANALYTICS_DARK_DESIGN_V1

def _mct_chart(chart_rows, stats, label, kind, year, month, *, period='Month'):
    import json
    from datetime import timedelta
    import streamlit.components.v1 as components
    first, end = _mp_dates(year, month, period)
    last = end - timedelta(days=1)
    entities = list(stats['entity_order'])
    if not entities:
        return
    payload = json.dumps({'rows': chart_rows, 'entities': entities, 'venues': list(stats['venue_order']), 'label': label, 'period': period, 'dates': f'{first.isoformat()} — {last.isoformat()}', 'total': stats['total'], 'valid': stats['valid'], 'missing': stats['missing'], 'invalid': stats['invalid'], 'invalid_dates': stats['invalid_dates']}, ensure_ascii=True, allow_nan=False)
    payload = payload.replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026')
    html = '<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width,initial-scale=1">\n<meta name="color-scheme" content="dark">\n<style>\n:root{\n  color-scheme:dark;\n  --bg:#0b1120;--panel:#111b2e;--raised:#17243b;\n  --line:#27354d;--fg:#edf3ff;--muted:#9aacc7;\n  --accent:#8ba9ff;\n}\n*{box-sizing:border-box}\n[hidden]{display:none!important}\nhtml,body{\n  margin:0;background:var(--bg);color:var(--fg);\n  font-family:Inter,ui-sans-serif,system-ui,-apple-system,\n    BlinkMacSystemFont,"Segoe UI",sans-serif;\n  -webkit-text-size-adjust:100%;\n  font-variant-numeric:tabular-nums;\n}\nbody{\n  padding:18px 18px 28px;\n  -webkit-overflow-scrolling:touch;\n}\n.header{\n  display:flex;justify-content:space-between;\n  gap:12px;align-items:flex-start;margin-bottom:18px;\n}\n.eyebrow{\n  font-size:10px;letter-spacing:.16em;\n  font-weight:700;color:var(--accent);margin-bottom:6px;\n}\n.title{\n  font-size:22px;font-weight:650;letter-spacing:-.025em;\n}\n.subtitle{\n  font-size:12px;color:var(--muted);\n  margin-top:7px;line-height:1.5;\n}\nbutton,select{\n  font:inherit;color:inherit;\n  border:1px solid var(--line);\n  background:var(--panel);border-radius:9px;\n  min-height:44px;padding:8px 12px;\n  touch-action:manipulation;font-size:14px;\n}\nselect{font-size:16px}\nbutton{cursor:pointer}\nbutton:disabled{opacity:.35;cursor:default}\nbutton:hover:not(:disabled){\n  border-color:#55729e;background:var(--raised);\n}\nbutton:focus-visible,select:focus-visible{\n  outline:2px solid #a6baff;outline-offset:3px;\n}\n.metrics{\n  display:grid;grid-template-columns:repeat(4,minmax(0,1fr));\n  gap:10px;margin-bottom:20px;\n}\n.metric{\n  text-align:left;min-height:95px;padding:15px;\n  background:linear-gradient(145deg,#14213a,#101a2d);\n  border-radius:13px;\n}\n.metric-label{\n  display:block;font-size:11px;font-weight:500;\n  color:var(--muted);margin-bottom:11px;\n}\n.metric-value{\n  display:block;font-size:clamp(17px,2.4vw,25px);\n  font-weight:650;letter-spacing:-.03em;\n  overflow-wrap:anywhere;\n}\n.metric:first-child{border-color:#3a547e}\n.metric:first-child .metric-value{color:#bbccff}\n.chart-panel{\n  border:1px solid var(--line);border-radius:14px;\n  padding:14px;background:var(--panel);\n}\n.chart-heading{\n  display:flex;justify-content:space-between;\n  align-items:center;gap:12px;\n}\n.section-title{font-size:14px;font-weight:650}\n.micro{\n  font-size:11px;line-height:1.5;color:var(--muted);\n}\n.quality{\n  font-size:11px;color:#b8c7e3;\n  background:transparent;border:none;\n  min-height:36px;padding:4px 6px;\n}\n#legend{\n  display:flex;flex-wrap:wrap;\n  gap:8px 14px;margin:14px 0 8px;\n}\n.legend-item{\n  display:inline-flex;align-items:center;gap:6px;\n  color:#bdcbe0;font-size:11px;overflow-wrap:anywhere;\n}\n.swatch{\n  display:inline-block;width:8px;height:8px;\n  border-radius:3px;flex-shrink:0;\n}\n.toolbar{\n  display:flex;flex-wrap:wrap;align-items:center;\n  justify-content:space-between;gap:10px;\n  margin:12px 0 6px;padding-top:12px;\n  border-top:1px solid var(--line);\n}\n.navigation{\n  display:flex;align-items:center;gap:8px;\n}\n.navigation button{min-width:44px;padding:8px}\n.size-label{\n  display:flex;gap:8px;align-items:center;\n  color:var(--muted);font-size:11px;\n}\n.size-label select{min-width:70px}\n.footer{\n  margin-top:12px;border-top:1px solid var(--line);\n  padding-top:12px;\n}\n#axis{display:block;width:100%;height:28px}\n.bar-row{\n  padding:9px 0 11px;border-top:1px solid #1c2a40;\n}\n.row-head{\n  display:flex;align-items:center;\n  justify-content:space-between;gap:10px;\n}\n.name{\n  flex:1;display:flex;gap:10px;align-items:center;\n  text-align:left;min-width:0;border:none;\n  background:transparent;padding:0;min-height:44px;\n}\n.name:hover:not(:disabled){\n  background:transparent;border-color:transparent;\n}\n.rank{\n  font-size:11px;width:23px;\n  color:#7087a9;flex-shrink:0;\n}\n.entity-name{\n  font-size:13px;font-weight:550;overflow-wrap:anywhere;\n}\n.row-total{\n  text-align:right;font-size:13px;font-weight:650;\n  max-width:45%;overflow-wrap:anywhere;\n}\n.bar{\n  display:block;width:100%;height:34px;touch-action:pan-y;\n}\n.segment{cursor:pointer}\n.segment:focus{\n  outline:none;stroke:#e9f1ff;stroke-width:2;\n}\n#tip{\n  position:absolute;z-index:30;width:390px;\n  max-width:calc(100% - 24px);max-height:65vh;\n  overflow:auto;-webkit-overflow-scrolling:touch;\n  background:#19263d;color:#edf3ff;\n  border:1px solid #48638b;border-radius:13px;\n  padding:15px;box-shadow:0 16px 50px #0009;\n  font-size:12px;line-height:1.6;overflow-wrap:anywhere;\n}\n#tip strong{\n  display:block;font-size:14px;margin:0 52px 4px 0;\n}\n.close{\n  float:right;min-height:36px;\n  padding:4px 8px;font-size:11px;\n}\n.tip-rule{\n  border-top:1px solid #344864;margin:10px 0;\n}\n.tip-line{\n  display:flex;justify-content:space-between;\n  gap:15px;margin:3px 0;\n}\n.tip-line span:first-child{color:#aabbd6}\n.tip-line span:last-child{\n  text-align:right;font-weight:600;\n}\n.breakdown{\n  width:100%;border-collapse:collapse;\n  margin-top:9px;font-size:11px;\n}\n.breakdown th{\n  text-align:left;color:#aabbd6;font-weight:500;\n  padding:6px 4px;border-bottom:1px solid #344864;\n}\n.breakdown td{\n  padding:6px 4px;border-bottom:1px solid #293b55;\n}\n.breakdown th:not(:first-child),\n.breakdown td:not(:first-child){text-align:right}\n.note{\n  color:#aabbd6;font-size:11px;margin-top:10px;\n}\n@media(max-width:650px){\n  body{padding:12px}\n  .metrics{\n    grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;\n  }\n  .metric{min-height:85px;padding:12px}\n  .title{font-size:19px}\n  .chart-panel{padding:10px}\n  .metric-value{font-size:21px}\n  .header{margin-bottom:14px}\n}\n@media(prefers-reduced-motion:reduce){\n  *{scroll-behavior:auto!important}\n}\n</style>\n</head>\n<body>\n<header class="header">\n  <div>\n    <div class="eyebrow">PRIZE ANALYTICS</div>\n    <div id="title" class="title"></div>\n    <div id="subtitle" class="subtitle"></div>\n  </div>\n  <button\n    id="about"\n    type="button"\n    aria-label="About these totals">\n    About totals\n  </button>\n</header>\n\n<div class="metrics">\n  <button type="button" class="metric" id="kpiTotal">\n    <span class="metric-label">Recorded prize</span>\n    <span class="metric-value" id="total"></span>\n  </button>\n  <button type="button" class="metric" id="kpiRecords">\n    <span class="metric-label">Valid-prize checklists</span>\n    <span class="metric-value" id="records"></span>\n  </button>\n  <button type="button" class="metric" id="kpiNames">\n    <span class="metric-label" id="namesLabel"></span>\n    <span class="metric-value" id="names"></span>\n  </button>\n  <button type="button" class="metric" id="kpiVenues">\n    <span class="metric-label">Venues</span>\n    <span class="metric-value" id="venues"></span>\n  </button>\n</div>\n\n<section class="chart-panel">\n  <div class="chart-heading">\n    <div>\n      <div class="section-title">Prize by venue</div>\n      <div class="micro">\n        Ranked by total prize. Tap a segment for details;\n        tap a name for every venue.\n      </div>\n    </div>\n    <button\n      id="quality"\n      class="quality"\n      type="button">\n    </button>\n  </div>\n\n  <div id="legend"></div>\n\n  <div class="toolbar">\n    <div class="navigation">\n      <button\n        id="previous"\n        type="button"\n        aria-label="Previous chart view">\n        Previous\n      </button>\n      <span id="page" class="micro"></span>\n      <button\n        id="next"\n        type="button"\n        aria-label="Next chart view">\n        Next\n      </button>\n    </div>\n    <label class="size-label" for="pageSize">\n      Bars per view\n      <select id="pageSize">\n        <option>8</option>\n        <option>12</option>\n        <option>20</option>\n        <option selected>50</option>\n        <option>100</option>\n      </select>\n    </label>\n  </div>\n\n  <svg id="axis" aria-label="Recorded prize scale"></svg>\n  <div id="rows"></div>\n\n  <div class="toolbar footer">\n    <span id="range" class="micro"></span>\n    <div class="navigation">\n      <button id="previousBottom" type="button">Previous</button>\n      <button id="nextBottom" type="button">Next</button>\n    </div>\n  </div>\n</section>\n\n<div\n  id="tip"\n  role="dialog"\n  aria-label="Prize details"\n  hidden>\n</div>\n\n<script>\n"use strict";\n\nconst data=__MPD_DATA__;\nconst byId=id=>document.getElementById(id);\nconst ns="http://www.w3.org/2000/svg";\nconst tip=byId("tip");\n\nconst colors=[\n  "#88a8ff","#55d4c4","#f0bb72","#bd9bff","#f08fa8",\n  "#70bbeb","#b6d87c","#de9be2","#ed9c72","#a1b8d4",\n  "#6798e8","#39b4a6","#d5a35d","#9874dd","#ce718d",\n  "#5499c5","#92b15e","#bb79bd","#c97e53","#7b95b5"\n];\n\nconst color=index=>index<colors.length\n  ?colors[index]\n  :"hsl("+((index*137.508)%360)+",65%,65%)";\n\nconst number=value=>new Intl.NumberFormat(\n  undefined,\n  {maximumFractionDigits:20}\n).format(value);\n\nconst money=value=>"JPY "+number(value);\nconst percent=value=>(value*100).toFixed(1)+"%";\n\nconst matrix=new Map();\nconst totals=new Map();\n\ndata.entities.forEach(name=>{\n  matrix.set(name,new Map());\n  totals.set(name,0);\n});\n\ndata.rows.forEach(row=>{\n  if(matrix.has(row.entity)){\n    matrix.get(row.entity).set(row.venue,row);\n    totals.set(row.entity,row.entity_total);\n  }\n});\n\nconst maximum=Math.max(\n  1,\n  data.entities.reduce(\n    (current,name)=>Math.max(\n      current,\n      totals.get(name)||0\n    ),\n    0\n  )\n);\n\nlet page=0;\nlet pageSize=50;\nlet entries=new Map();\nlet active=null;\nlet pinned=false;\nlet hideTimer=null;\n\nbyId("title").textContent=\n  data.label+" prize comparison";\n\nbyId("subtitle").textContent=\n  data.period+"  /  "+data.dates;\n\nbyId("total").textContent=money(data.total);\nbyId("records").textContent=number(data.valid);\n\nbyId("namesLabel").textContent=\n  "Selected "+\n  (\n    data.label==="Horse Owner"\n      ?"horse owners"\n      :data.label.toLowerCase()+"s"\n  );\n\nbyId("names").textContent=\n  number(data.entities.length);\n\nbyId("venues").textContent=\n  number(data.venues.length);\n\nconst excluded=\n  data.missing+data.invalid+data.invalid_dates;\n\nbyId("quality").textContent=excluded\n  ?number(excluded)+" excluded records"\n  :"Recorded data";\n\ndata.venues.forEach((name,index)=>{\n  const item=document.createElement("span");\n  const swatch=document.createElement("span");\n  const label=document.createElement("span");\n\n  item.className="legend-item";\n  swatch.className="swatch";\n  swatch.style.background=color(index);\n  label.textContent=name;\n\n  item.append(swatch,label);\n  byId("legend").appendChild(item);\n});\n\nfunction text(parent,tag,value,className){\n  const item=document.createElement(tag);\n  item.textContent=value;\n\n  if(className){\n    item.className=className;\n  }\n\n  parent.appendChild(item);\n  return item;\n}\n\nfunction line(key,value){\n  const row=document.createElement("div");\n  row.className="tip-line";\n\n  text(row,"span",key);\n  text(row,"span",value);\n  tip.appendChild(row);\n}\n\nfunction rule(){\n  const item=document.createElement("div");\n  item.className="tip-rule";\n  tip.appendChild(item);\n}\n\nfunction resetTip(){\n  tip.replaceChildren();\n\n  const close=text(\n    tip,\n    "button",\n    "Close",\n    "close"\n  );\n\n  close.type="button";\n  close.addEventListener("click",hide);\n}\n\nfunction highlight(){\n  entries.forEach((entry,entityIndex)=>{\n    entry.segments.forEach((rect,venueIndex)=>{\n      rect.setAttribute(\n        "stroke",\n        active&&\n        active.type==="bar"&&\n        active.ei===entityIndex&&\n        active.vi===venueIndex\n          ?"#edf3ff"\n          :"none"\n      );\n    });\n  });\n}\n\nfunction hide(){\n  clearTimeout(hideTimer);\n  tip.hidden=true;\n  active=null;\n  pinned=false;\n  document.body.style.paddingBottom="28px";\n  highlight();\n}\n\nfunction anchor(){\n  if(!active){\n    return null;\n  }\n\n  if(active.type==="bar"){\n    return (\n      entries.get(active.ei)||{}\n    ).svg;\n  }\n\n  return byId(active.id);\n}\n\nfunction place(scroll){\n  const item=anchor();\n\n  if(!item){\n    return;\n  }\n\n  tip.hidden=false;\n\n  const box=item.getBoundingClientRect();\n  const width=tip.offsetWidth;\n\n  tip.style.left=Math.max(\n    12,\n    Math.min(\n      box.left+window.scrollX,\n      window.innerWidth-width-12\n    )\n  )+"px";\n\n  // Bar details stay below the selected bar.\n  tip.style.top=(\n    box.bottom+window.scrollY+8\n  )+"px";\n\n  document.body.style.paddingBottom=(\n    tip.offsetHeight+30\n  )+"px";\n\n  if(scroll){\n    const rect=tip.getBoundingClientRect();\n\n    if(\n      rect.bottom>window.innerHeight||\n      rect.top<0\n    ){\n      tip.scrollIntoView({\n        block:"nearest",\n        behavior:window.matchMedia(\n          "(prefers-reduced-motion: reduce)"\n        ).matches\n          ?"auto"\n          :"smooth"\n      });\n    }\n  }\n}\n\nfunction about(id,pin){\n  clearTimeout(hideTimer);\n  active={type:"about",id:id};\n  pinned=pin;\n\n  resetTip();\n\n  text(\n    tip,\n    "strong",\n    "About the recorded totals"\n  );\n\n  text(tip,"div",data.dates,"micro");\n  rule();\n\n  line("Recorded prize",money(data.total));\n  line("Valid-prize checklists",number(data.valid));\n  line("Missing prize",number(data.missing));\n  line("Invalid prize",number(data.invalid));\n  line("Invalid race date",number(data.invalid_dates));\n\n  text(\n    tip,\n    "div",\n    "Uses your saved checklist prizes and race dates, "+\n    "across all finishing places. Review filters do not apply. "+\n    "Zero prizes are valid; missing, negative and non-finite "+\n    "prizes are excluded. These totals are not calculated "+\n    "jockey fees, trainer fees or ownership payout shares. "+\n    "Missing reference names are not selectable. "+\n    "A calendar-year period includes January–December; "+\n    "rolling periods end in the selected month.",\n    "note"\n  );\n\n  highlight();\n  place(pin);\n}\n\nfunction barDetails(entityIndex,venueIndex,pin){\n  clearTimeout(hideTimer);\n\n  const entry=entries.get(entityIndex);\n\n  if(!entry){\n    return;\n  }\n\n  const name=data.entities[entityIndex];\n  const total=totals.get(name)||0;\n\n  const row=venueIndex===null\n    ?null\n    :matrix.get(name).get(data.venues[venueIndex]);\n\n  active={\n    type:"bar",\n    ei:entityIndex,\n    vi:venueIndex\n  };\n\n  pinned=pin;\n  resetTip();\n\n  text(tip,"strong",name);\n  text(tip,"div",data.dates,"micro");\n  rule();\n\n  if(venueIndex!==null){\n    line("Venue",data.venues[venueIndex]);\n    line("Venue prize",money(row?row.prize:0));\n\n    line(\n      "Share of participant total",\n      percent(\n        total>0\n          ?(row?row.prize:0)/total\n          :0\n      )\n    );\n\n    line(\n      "Valid-prize checklists",\n      number(row?row.checklists:0)\n    );\n\n    rule();\n  }\n\n  line("Participant total",money(total));\n\n  line(\n    "Share of comparison total",\n    percent(\n      data.total>0\n        ?total/data.total\n        :0\n    )\n  );\n\n  if(venueIndex===null){\n    line(\n      "Valid-prize checklists",\n      number(\n        Array.from(\n          matrix.get(name).values()\n        ).reduce(\n          (sum,item)=>sum+item.checklists,\n          0\n        )\n      )\n    );\n\n    if(data.venues.length){\n      const table=document.createElement("table");\n      table.className="breakdown";\n\n      const head=document.createElement("tr");\n\n      ["Venue","Prize (JPY)","Records"].forEach(value=>{\n        text(head,"th",value);\n      });\n\n      table.appendChild(head);\n\n      data.venues.forEach(venue=>{\n        const record=matrix.get(name).get(venue);\n        const tableRow=document.createElement("tr");\n\n        text(tableRow,"td",venue);\n\n        text(\n          tableRow,\n          "td",\n          number(record?record.prize:0)\n        );\n\n        text(\n          tableRow,\n          "td",\n          number(record?record.checklists:0)\n        );\n\n        table.appendChild(tableRow);\n      });\n\n      tip.appendChild(table);\n\n    }else{\n      text(\n        tip,\n        "div",\n        "No valid prize values were recorded for this selection.",\n        "note"\n      );\n    }\n  }\n\n  highlight();\n  place(pin);\n}\n\nfunction laterHide(){\n  if(!pinned){\n    clearTimeout(hideTimer);\n    hideTimer=setTimeout(hide,180);\n  }\n}\n\nfunction svgElement(svg,tag,attributes,value){\n  const node=document.createElementNS(ns,tag);\n\n  Object.entries(attributes).forEach(([key,item])=>{\n    node.setAttribute(key,String(item));\n  });\n\n  if(value!==undefined){\n    node.textContent=value;\n  }\n\n  svg.appendChild(node);\n  return node;\n}\n\nfunction bindSegment(node,entityIndex,venueIndex){\n  node.setAttribute("tabindex","0");\n  node.setAttribute("role","button");\n  node.classList.add("segment");\n\n  node.setAttribute(\n    "aria-label",\n    data.entities[entityIndex]+", "+\n    (\n      venueIndex===null\n        ?"all venues"\n        :data.venues[venueIndex]\n    )+", show prize details"\n  );\n\n  node.addEventListener("click",()=>{\n    barDetails(entityIndex,venueIndex,true);\n  });\n\n  node.addEventListener("keydown",event=>{\n    if(\n      event.key==="Enter"||\n      event.key===" "\n    ){\n      event.preventDefault();\n      barDetails(entityIndex,venueIndex,true);\n    }\n  });\n\n  node.addEventListener("pointerenter",event=>{\n    if(\n      event.pointerType==="mouse"&&\n      !pinned\n    ){\n      barDetails(entityIndex,venueIndex,false);\n    }\n  });\n\n  node.addEventListener("pointerleave",laterHide);\n\n  node.addEventListener("focus",()=>{\n    if(!pinned){\n      barDetails(entityIndex,venueIndex,false);\n    }\n  });\n\n  node.addEventListener("blur",laterHide);\n}\n\nfunction paint(){\n  const axis=byId("axis");\n  const width=Math.max(\n    240,\n    axis.clientWidth||700\n  );\n\n  axis.replaceChildren();\n  axis.setAttribute(\n    "viewBox",\n    "0 0 "+width+" 28"\n  );\n\n  [0,maximum/2,maximum].forEach((value,index)=>{\n    svgElement(\n      axis,\n      "text",\n      {\n        x:(value/maximum)*width,\n        y:19,\n        fill:"#8398b8",\n        "font-size":10,\n        "text-anchor":index===0\n          ?"start"\n          :index===2\n            ?"end"\n            :"middle"\n      },\n      new Intl.NumberFormat(\n        undefined,\n        {\n          notation:"compact",\n          maximumFractionDigits:1\n        }\n      ).format(value)\n    );\n  });\n\n  entries.forEach((entry,entityIndex)=>{\n    entry.svg.replaceChildren();\n    entry.segments=new Map();\n\n    const width=Math.max(\n      240,\n      entry.svg.clientWidth||700\n    );\n\n    entry.svg.setAttribute(\n      "viewBox",\n      "0 0 "+width+" 34"\n    );\n\n    const hit=svgElement(\n      entry.svg,\n      "rect",\n      {\n        x:0,\n        y:0,\n        width:width,\n        height:34,\n        rx:5,\n        fill:"#0c1526"\n      }\n    );\n\n    bindSegment(\n      hit,\n      entityIndex,\n      null\n    );\n\n    let offset=0;\n    const name=data.entities[entityIndex];\n\n    data.venues.forEach((venue,venueIndex)=>{\n      const row=matrix.get(name).get(venue);\n      const value=row?row.prize:0;\n\n      if(value>0){\n        const rect=svgElement(\n          entry.svg,\n          "rect",\n          {\n            x:(offset/maximum)*width,\n            y:3,\n            width:(value/maximum)*width,\n            height:28,\n            fill:color(venueIndex),\n            stroke:"none",\n            "stroke-width":2\n          }\n        );\n\n        entry.segments.set(\n          venueIndex,\n          rect\n        );\n\n        bindSegment(\n          rect,\n          entityIndex,\n          venueIndex\n        );\n      }\n\n      offset+=value;\n    });\n  });\n\n  highlight();\n\n  if(active&&!tip.hidden){\n    place(false);\n  }\n}\n\nfunction render(){\n  byId("rows").replaceChildren();\n  entries=new Map();\n\n  const start=page*pageSize;\n\n  const end=Math.min(\n    data.entities.length,\n    start+pageSize\n  );\n\n  for(\n    let entityIndex=start;\n    entityIndex<end;\n    entityIndex++\n  ){\n    const row=document.createElement("section");\n    const head=document.createElement("div");\n    const name=document.createElement("button");\n    const total=document.createElement("span");\n    const svg=document.createElementNS(ns,"svg");\n\n    row.className="bar-row";\n    head.className="row-head";\n\n    name.type="button";\n    name.className="name";\n\n    text(\n      name,\n      "span",\n      String(entityIndex+1).padStart(2,"0"),\n      "rank"\n    );\n\n    text(\n      name,\n      "span",\n      data.entities[entityIndex],\n      "entity-name"\n    );\n\n    name.addEventListener("click",()=>{\n      barDetails(entityIndex,null,true);\n    });\n\n    total.className="row-total";\n    total.textContent=money(\n      totals.get(data.entities[entityIndex])||0\n    );\n\n    head.append(name,total);\n\n    svg.classList.add("bar");\n    svg.setAttribute("role","group");\n\n    svg.setAttribute(\n      "aria-label",\n      data.entities[entityIndex]+" prize by venue"\n    );\n\n    row.append(head,svg);\n    byId("rows").appendChild(row);\n\n    entries.set(\n      entityIndex,\n      {\n        svg:svg,\n        segments:new Map()\n      }\n    );\n  }\n\n  const pages=Math.max(\n    1,\n    Math.ceil(data.entities.length/pageSize)\n  );\n\n  byId("page").textContent=\n    (page+1)+" / "+pages;\n\n  byId("range").textContent=\n    "Showing "+(start+1)+"–"+end+\n    " of "+data.entities.length+\n    "  ·  Same prize scale across views";\n\n  ["previous","previousBottom"].forEach(id=>{\n    byId(id).disabled=page===0;\n  });\n\n  ["next","nextBottom"].forEach(id=>{\n    byId(id).disabled=page>=pages-1;\n  });\n\n  paint();\n}\n\nfunction move(amount){\n  hide();\n\n  page=Math.max(\n    0,\n    Math.min(\n      Math.ceil(data.entities.length/pageSize)-1,\n      page+amount\n    )\n  );\n\n  render();\n  window.scrollTo({top:0});\n}\n\n["previous","previousBottom"].forEach(id=>{\n  byId(id).addEventListener("click",()=>{\n    move(-1);\n  });\n});\n\n["next","nextBottom"].forEach(id=>{\n  byId(id).addEventListener("click",()=>{\n    move(1);\n  });\n});\n\nbyId("pageSize").addEventListener("change",event=>{\n  hide();\n  pageSize=Number(event.target.value);\n  page=0;\n  render();\n});\n\n[\n  "about",\n  "quality",\n  "kpiTotal",\n  "kpiRecords",\n  "kpiNames",\n  "kpiVenues"\n].forEach(id=>{\n  const item=byId(id);\n\n  item.addEventListener("click",()=>{\n    about(id,true);\n  });\n\n  item.addEventListener("pointerenter",event=>{\n    if(\n      event.pointerType==="mouse"&&\n      !pinned\n    ){\n      about(id,false);\n    }\n  });\n\n  item.addEventListener(\n    "pointerleave",\n    laterHide\n  );\n});\n\ntip.addEventListener("pointerenter",()=>{\n  clearTimeout(hideTimer);\n});\n\ntip.addEventListener(\n  "pointerleave",\n  laterHide\n);\n\ndocument.addEventListener("pointerdown",event=>{\n  if(\n    !tip.hidden&&\n    !tip.contains(event.target)&&\n    !event.target.closest(\n      ".bar-row,.metric,#about,#quality"\n    )\n  ){\n    hide();\n  }\n});\n\ndocument.addEventListener("keydown",event=>{\n  if(event.key==="Escape"){\n    hide();\n  }\n});\n\nlet resizeTimer;\n\nwindow.addEventListener("resize",()=>{\n  clearTimeout(resizeTimer);\n  resizeTimer=setTimeout(paint,100);\n});\n\nrender();\n</script>\n</body>\n</html>'
    components.html(html.replace('__MPD_DATA__', payload, 1), height=880, scrolling=True)



def _rtn_require_native():
    import inspect

    try:
        supported = (
            "accept_new_options"
            in inspect.signature(st.selectbox).parameters
        )
    except (TypeError, ValueError):
        supported = False

    if not supported:
        st.error(
            "Race-name entry requires a Streamlit version "
            "supporting selectbox accept_new_options. "
            "Upgrade and restart: "
            "python -m pip install --upgrade streamlit"
        )
        st.stop()


def _rtn_input(owner_id, key, current_id=None):
    rows = get_user_race_names(owner_id)

    options = [None]

    for row in rows:
        name = str(row["race_name"]).strip()

        if name and name not in options:
            options.append(name)

    current = next(
        (
            str(row["race_name"]).strip()
            for row in rows
            if row["id"] == current_id
        ),
        None,
    )

    if current not in options:
        current = None

    selected = st.selectbox(
        "Race name",
        options,
        index=(
            None
            if key in st.session_state
            else options.index(current)
        ),
        format_func=lambda value: (
            "(Select or type a race name)"
            if value is None
            else value
        ),
        key=key,
        accept_new_options=True,
        placeholder=(
            "Select a saved race name or type a new one"
        ),
        help=(
            "Select a suggestion, or type a new name "
            "and press Enter. New race names are registered "
            "when the template is successfully saved."
        ),
    )

    if selected is None or not str(selected).strip():
        return None, ""

    name = str(selected).strip()

    exact = [
        row
        for row in rows
        if str(row["race_name"]).strip() == name
    ]

    matches = exact or [
        row
        for row in rows
        if str(row["race_name"]).strip().casefold()
        == name.casefold()
    ]

    if matches:
        row = next(
            (
                row
                for row in matches
                if row["id"] == current_id
            ),
            matches[0],
        )

        return row["id"], ""

    # Existing save/update functions register this new name
    # inside their database transaction.
    return None, name

def _mc_config(kind):
    options = {'jockey': ('jockey_id', 'jockey_name', 'Jockey', 'Jockeys', get_user_jockeys), 'owner': ('horse_owner_id', 'horse_owner_name', 'Horse Owner', 'Horse Owners', get_user_horse_owners), 'trainer': ('trainer_id', 'trainer_name', 'Trainer', 'Trainers', get_user_trainers)}
    if kind not in options:
        raise ValueError('Unknown monthly comparison type.')
    return options[kind]



def _mc_bounds(year, month):
    from datetime import date

    start = date(int(year), int(month), 1)

    if start.month == 12:
        end = date(start.year + 1, 1, 1)
    else:
        end = date(start.year, start.month + 1, 1)

    return start.isoformat(), end.isoformat()


def _mc_fetch(owner_id, kind, year, month, *, period='Month'):
    column = _mc_config(kind)[0]
    start, end = _mp_bounds(year, month, period)
    conn = get_db_connection()
    try:
        return [dict(row) for row in conn.execute(f'SELECT c.id,c.date_of_race,c.{column} AS entity_id,c.venue_id,v.venue_name,c.prize FROM checklists c LEFT JOIN venues v ON v.id=c.venue_id AND v.owner_id=c.owner_id WHERE c.owner_id=? AND c.date_of_race>=? AND c.date_of_race<?', (owner_id, start, end)).fetchall()]
    finally:
        conn.close()



def _mc_names(rows, column):
    from collections import Counter

    names = {
        row["id"]: str(row.get(column) or "(Unnamed)")
        for row in rows
    }

    counts = Counter(names.values())

    return {
        item_id: (
            name
            if counts[name] == 1
            else f"{name} (#{item_id})"
        )
        for item_id, name in names.items()
    }


def _mc_prepare(rows, names, selected, year, month, label, *, period='Month'):
    _mp_range_start, _mp_range_end = _mp_dates(year, month, period)
    import math
    from datetime import date
    from collections import Counter, defaultdict
    selected = list(dict.fromkeys((item_id for item_id in selected if item_id in names)))
    selected_set = set(selected)
    groups = defaultdict(list)
    venues = {}
    valid_counts = Counter()
    missing_counts = Counter()
    invalid_counts = Counter()
    invalid_dates = 0
    for row in rows:
        entity_id = row['entity_id']
        if entity_id not in selected_set:
            continue
        try:
            race_date = date.fromisoformat(str(row['date_of_race'])[:10])
        except (ValueError, TypeError):
            invalid_dates += 1
            continue
        if not _mp_range_start <= race_date < _mp_range_end:
            continue
        raw = row.get('prize')
        if raw is None or (isinstance(raw, str) and (not raw.strip())):
            missing_counts[entity_id] += 1
            continue
        try:
            prize = float(raw)
            if not math.isfinite(prize) or prize < 0:
                raise ValueError()
        except (ValueError, TypeError, OverflowError):
            invalid_counts[entity_id] += 1
            continue
        venue_id = row.get('venue_id')
        venues[venue_id] = str(row.get('venue_name') or ('(No venue recorded)' if venue_id is None else '(Unavailable venue)'))
        groups[entity_id, venue_id].append(prize)
        valid_counts[entity_id] += 1
    duplicates = Counter(venues.values())
    venue_names = {venue_id: name if duplicates[name] == 1 else f'{name} (#{venue_id})' for venue_id, name in venues.items()}
    venue_order = sorted(venues, key=lambda value: (venue_names[value].casefold(), str(value)))
    try:
        sums = {key: math.fsum(values) for key, values in groups.items()}
        totals = {entity_id: math.fsum((sums.get((entity_id, venue), 0.0) for venue in venue_order)) for entity_id in selected}
        total = math.fsum(totals.values())
    except OverflowError:
        raise ValueError('Prize totals overflowed. Check the recorded prize values.')
    if not all((math.isfinite(value) for value in list(sums.values()) + list(totals.values()) + [total])):
        raise ValueError('A prize total is not finite. Check the recorded prize values.')
    ordered = sorted(selected, key=lambda value: (-totals[value], names[value].casefold(), value))
    chart_rows = []
    table_rows = []
    for entity_id in ordered:
        record = {label + ' ID': entity_id, label: names[entity_id], 'Total Prize (JPY)': totals[entity_id], 'Checklists with valid prize': valid_counts[entity_id], 'Missing prize': missing_counts[entity_id], 'Invalid prize': invalid_counts[entity_id]}
        for rank, venue in enumerate(venue_order):
            prize = sums.get((entity_id, venue), 0.0)
            record['Venue: ' + venue_names[venue]] = prize
            chart_rows.append({'entity': names[entity_id], 'venue': venue_names[venue], 'prize': prize, 'entity_total': totals[entity_id], 'checklists': len(groups.get((entity_id, venue), [])), 'venue_order': rank})
        table_rows.append(record)
    return (chart_rows, table_rows, {'total': total, 'valid': sum(valid_counts.values()), 'missing': sum(missing_counts.values()), 'invalid': sum(invalid_counts.values()), 'invalid_dates': invalid_dates, 'venues': len(venues), 'entity_order': [names[item_id] for item_id in ordered], 'venue_order': [venue_names[venue] for venue in venue_order]})



def _mc_set_selected(key, values):
    st.session_state[key] = list(values)


def _mc_page(kind):
    import calendar
    import pandas as pd
    from datetime import datetime, timedelta, timezone
    owner_id = st.session_state.user_id
    column, name_column, label, plural, getter = _mc_config(kind)
    today = datetime.now(timezone(timedelta(hours=9))).date()
    prefix = f'mc_{kind}_{owner_id}'
    st.header(f'Prize Comparison by {label}')
    first, second = st.columns(2)
    with first:
        year = int(st.number_input('Year', min_value=1980, max_value=2100, value=today.year, step=1, key=prefix + '_year'))
    with second:
        month = st.selectbox('Month', list(range(1, 13)), index=today.month - 1, format_func=lambda value: f'{value:02d} — {calendar.month_name[value]}', key=prefix + '_month')
    from datetime import timedelta
    period = st.radio('Data period', ['Month', '3 months', '6 months', 'Annual (calendar year)'], horizontal=True, key=prefix + '_period')
    range_start, range_end = _mp_dates(year, month, period)
    range_last = range_end - timedelta(days=1)
    names = _mc_names(getter(owner_id), name_column)
    if not names:
        st.info(f'Register {plural.lower()} or save checklist references first.')
        return
    rows = _mc_fetch(owner_id, kind, year, month, period=period)
    options = sorted(names, key=lambda value: (names[value].casefold(), value))
    present = {row['entity_id'] for row in rows}
    initial = [item_id for item_id in options if item_id in present]
    selection_key = f'{prefix}_selected_{range_start.isoformat()}_{range_end.isoformat()}'
    if selection_key in st.session_state:
        st.session_state[selection_key] = [item_id for item_id in st.session_state[selection_key] if item_id in names]
    all_column, clear_column = st.columns(2)
    with all_column:
        st.button('Select all registered ' + plural.lower(), key=prefix + '_all', on_click=_mc_set_selected, args=(selection_key, options))
    with clear_column:
        st.button('Clear selection', key=prefix + '_clear', on_click=_mc_set_selected, args=(selection_key, []))
    selected = st.multiselect('Compare ' + plural.lower(), options, default=None if selection_key in st.session_state else initial, format_func=lambda value: names[value], key=selection_key, help="Defaults to registered participants appearing in the selected period's checklist records. Select all registered to include names with no records. An empty selection shows no comparison.")
    if not selected:
        st.info(f'Select one or more {plural.lower()} to compare.')
        return
    try:
        chart_rows, table_rows, stats = _mc_prepare(rows, names, selected, year, month, label, period=period)
    except ValueError as error:
        st.error(str(error))
        return
    _mct_chart(chart_rows, stats, label, kind, year, month, period=period)
    st.subheader(f'{period} — Prize Totals and Venue Breakdown')
    table = pd.DataFrame(table_rows)
    st.dataframe(table, hide_index=True, width='stretch')
    st.download_button('Download Comparison CSV', table.to_csv(index=False).encode('utf-8-sig'), file_name=f'prize_{kind}_{range_start.isoformat()}_to_{range_last.isoformat()}.csv', mime='text/csv', key=prefix + '_download')





def _crf_key(owner_id, entry_id, field):
    return f"crf_reference_{owner_id}_{entry_id}_{field}"


def _crf_require_native():
    import inspect

    try:
        supported = (
            "accept_new_options"
            in inspect.signature(st.selectbox).parameters
        )
    except (TypeError, ValueError):
        supported = False

    if not supported:
        st.error(
            "This editor requires a Streamlit version supporting "
            "selectbox accept_new_options. Upgrade Streamlit "
            "and restart: "
            "python -m pip install --upgrade streamlit"
        )
        st.stop()


def _crf_reference(
    label,
    owner_id,
    entry_id,
    field,
    labels,
    ids,
    current_id,
    return_id=False,
):
    options = [None]

    for item_id, name in zip(ids, labels):
        if item_id is not None:
            name = str(name).strip()

            if name and name not in options:
                options.append(name)

    current_name = next(
        (
            str(name).strip()
            for item_id, name in zip(ids, labels)
            if item_id == current_id
            and item_id is not None
        ),
        None,
    )

    if current_name not in options:
        current_name = None

    key = _crf_key(
        owner_id,
        entry_id,
        field,
    )

    selected = st.selectbox(
        label,
        options=options,
        index=(
            None
            if key in st.session_state
            else options.index(current_name)
        ),
        format_func=lambda value: (
            "(No selection)"
            if value is None
            else value
        ),
        key=key,
        accept_new_options=True,
        placeholder=(
            "Select an existing name or type a new name"
        ),
        help=(
            "Select a suggestion, or type a new name "
            "and press Enter. New names are registered "
            "only when Update Checklist succeeds."
        ),
    )

    if selected is None or not str(selected).strip():
        return (
            None if return_id else 0
        ), ""

    name = str(selected).strip()

    exact = [
        (index, item_id)
        for index, (item_id, label_value)
        in enumerate(zip(ids, labels))
        if item_id is not None
        and str(label_value).strip() == name
    ]

    matching = exact or [
        (index, item_id)
        for index, (item_id, label_value)
        in enumerate(zip(ids, labels))
        if item_id is not None
        and str(label_value).strip().casefold()
        == name.casefold()
    ]

    if matching:
        # Preserve the current ID when duplicate display names exist.
        index, item_id = next(
            (
                pair
                for pair in matching
                if pair[1] == current_id
            ),
            matching[0],
        )

        return (
            item_id if return_id else index
        ), ""

    # A new name is passed to the existing transactional resolver.
    # No reference record is created while rendering the widget.
    return (
        None if return_id else 0
    ), name


def _crf_class(owner_id, entry):
    ids, labels = _rf_class_options(owner_id)

    return _crf_reference(
        "Race Class",
        owner_id,
        entry["id"],
        "race_class_id",
        labels,
        ids,
        entry.get("race_class_id"),
        return_id=True,
    )


def _crf_from_template(owner_id, entry_id, values):
    # The existing template callback supplies indexes.
    # Convert those to names for the new string-valued selectors.
    for widget, field, getter, name_column in (
        (
            "edit_race_idx",
            "race_name_id",
            get_user_race_names,
            "race_name",
        ),
        (
            "edit_venue_idx",
            "venue_id",
            get_user_venues,
            "venue_name",
        ),
    ):
        if widget in values:
            names = [None] + [
                str(row[name_column]).strip()
                for row in getter(owner_id)
            ]

            index = values[widget]

            if (
                not isinstance(index, int)
                or not 0 <= index < len(names)
            ):
                raise ValueError(
                    "The template selection is unavailable. "
                    "Reload the template."
                )

            st.session_state[
                _crf_key(owner_id, entry_id, field)
            ] = names[index]

    class_id = st.session_state.get(
        f"rf_editor_class_{owner_id}_{entry_id}"
    )

    if class_id is None:
        class_name = None

    else:
        rows = _rf_rows(
            "SELECT race_class_name FROM race_classes "
            "WHERE owner_id=? AND id=?",
            (owner_id, class_id),
        )

        if not rows:
            raise ValueError(
                "The template's race class is unavailable."
            )

        class_name = rows[0]["race_class_name"]

    st.session_state[
        _crf_key(owner_id, entry_id, "race_class_id")
    ] = class_name

def _cru_tables():
    return {
        "horse_id": ("horses", "horse_name"),
        "horse_owner_id": ("horse_owners", "horse_owner_name"),
        "jockey_id": ("jockeys", "jockey_name"),
        "previous_jockey_id": ("jockeys", "jockey_name"),
        "trainer_id": ("trainers", "trainer_name"),
        "breeding_farm_id": ("breeding_farms", "breeding_farm_name"),
        "stallion_id": ("stallions", "stallion_name"),
        "broodmare_sire_id": ("stallions", "stallion_name"),
        "venue_id": ("venues", "venue_name"),
        "previous_venue_id": ("venues", "venue_name"),
        "race_name_id": ("race_names", "race_name"),
        "race_class_id": ("race_classes", "race_class_name"),
    }


def _cru_new_key(owner_id, entry_id, field):
    return f"cru_new_{owner_id}_{entry_id}_{field}"




def _cru_mark_clear(owner_id, entry_id):
    st.session_state[
        f"cru_clear_{owner_id}_{entry_id}"
    ] = True


def _cru_prepare(owner_id, entry_id, widget_keys):
    clear_key = f"cru_clear_{owner_id}_{entry_id}"

    if st.session_state.pop(clear_key, False):
        for field in _cru_tables():
            st.session_state.pop(
                _cru_new_key(owner_id, entry_id, field),
                None,
            )

        # Reset keyed reference selectors before they are rendered.
        # New reference items can change their option indexes.
        for key in widget_keys:
            st.session_state.pop(key, None)


def _cru_clear_for_template(owner_id, entry_id, values):
    _crf_from_template(owner_id, entry_id, values)



def _cru_resolve(
    cursor,
    owner_id,
    checklist_id,
    changes,
    current,
):
    if changes is None:
        return current

    if (
        not isinstance(changes, dict)
        or set(changes) - set(current)
    ):
        raise ValueError("Invalid new-reference fields.")

    if any(
        not isinstance(value, str)
        for value in changes.values()
    ):
        raise ValueError(
            "New reference names must be text."
        )

    if not any(
        value.strip()
        for value in changes.values()
    ):
        return current

    if not cursor.execute(
        "SELECT 1 FROM checklists "
        "WHERE owner_id=? AND id=?",
        (owner_id, checklist_id),
    ).fetchone():
        raise ValueError(
            "Checklist is unavailable for this account."
        )

    result = dict(current)
    cache = {}

    for field, value in changes.items():
        name = value.strip()

        if not name:
            continue

        if len(name) > 200:
            raise ValueError(
                "New reference names must be "
                "200 characters or fewer."
            )

        # Table/column names come only from this fixed whitelist.
        table, column = _cru_tables()[field]

        if table not in cache:
            rows = cursor.execute(
                f"SELECT id,{column} FROM {table} "
                "WHERE owner_id=? ORDER BY id",
                (owner_id,),
            ).fetchall()

            cache[table] = {}

            for row in rows:
                normalized = (
                    str(row[column]).strip().casefold()
                )

                cache[table].setdefault(
                    normalized,
                    row["id"],
                )

        normalized = name.casefold()
        item_id = cache[table].get(normalized)

        if item_id is None:
            cursor.execute(
                f"INSERT INTO {table}(owner_id,{column}) "
                "VALUES (?,?)",
                (owner_id, name),
            )

            item_id = cursor.lastrowid
            cache[table][normalized] = item_id

        result[field] = item_id

    return result

def _rbl_move(owner_id, amount, total_pages):
    key = f"rbl_page_{owner_id}"
    current = int(st.session_state.get(key, 1) or 1)

    st.session_state[key] = max(
        1,
        min(total_pages, current + amount),
    )


def _rbl_navigation(owner_id, page, total_pages, position):
    left, middle, right = st.columns([1, 2, 1])

    with left:
        st.button(
            "Previous",
            key=f"rbl_previous_{position}_{owner_id}",
            disabled=page <= 1,
            on_click=_rbl_move,
            args=(owner_id, -1, total_pages),
        )

    with middle:
        if position == "top":
            page = int(
                st.number_input(
                    "Page",
                    min_value=1,
                    max_value=total_pages,
                    step=1,
                    value=None,
                    key=f"rbl_page_{owner_id}",
                )
                or 1
            )

        st.caption(
            f"Page {page:,} of {total_pages:,}"
            " · 20 articles per page"
        )

    with right:
        st.button(
            "Next",
            key=f"rbl_next_{position}_{owner_id}",
            disabled=page >= total_pages,
            on_click=_rbl_move,
            args=(owner_id, 1, total_pages),
        )

    return page


def _rbl_render(owner_id, templates):
    import json

    st.subheader("Articles")

    query = st.text_input(
        "Search titles, article text, or tags",
        key=f"rbl_search_text_{owner_id}",
    )

    tags = _rb_tag_input(
        owner_id,
        "Require tags — all selected tags must match",
        f"rbl_search_tags_{owner_id}",
    )

    _bt_filter_widget(owner_id)

    try:
        normalized_tags = _rb_tags(tags)

        signature = json.dumps(
            [
                query.strip(),
                sorted(normalized_tags),
                sorted(st.session_state.get(f"rbl_result_filter_{owner_id}") or []),
            ],
            ensure_ascii=False,
        )

        # The existing search helper returns 20 articles per page.
        count, rows = _rb_search(
            owner_id,
            query,
            tags,
            page=1,
        )

    except ValueError as error:
        st.error(str(error))
        return

    page_key = f"rbl_page_{owner_id}"
    signature_key = f"rbl_signature_{owner_id}"

    # Start from page one when search conditions change.
    if st.session_state.get(signature_key) != signature:
        st.session_state[signature_key] = signature
        st.session_state[page_key] = 1

    total_pages = max(1, (count + 19) // 20)

    page = max(
        1,
        min(
            total_pages,
            int(st.session_state.get(page_key, 1) or 1),
        ),
    )

    # Set state before creating the page-number widget.
    st.session_state[page_key] = page

    if not count:
        st.info(
            "No articles match these search conditions."
        )
        return

    page = _rbl_navigation(
        owner_id,
        page,
        total_pages,
        "top",
    )

    if page != 1:
        count, rows = _rb_search(
            owner_id,
            query,
            tags,
            page=page,
        )

    if not rows:
        st.info(
            "The results changed. Use Previous or change "
            "the search to refresh the list."
        )
        return

    first = (page - 1) * 20 + 1
    last = first + len(rows) - 1

    st.caption(
        f"Showing articles {first:,}–{last:,} "
        f"of {count:,}. Newest first."
    )

    ids = [row["id"] for row in rows]
    placeholders = ",".join("?" for _ in ids)

    # Fetch article text only for the current page.
    posts = {
        row["id"]: row
        for row in _rf_rows(
            "SELECT * FROM rf_blog_posts "
            "WHERE owner_id=? AND id IN ("
            + placeholders
            + ")",
            [owner_id] + ids,
        )
    }

    # Fetch tags for the current page in one query.
    tag_rows = _rf_rows(
        "SELECT pt.post_id,t.name "
        "FROM rf_blog_post_tags pt "
        "JOIN rf_blog_tags t ON t.id=pt.tag_id "
        "JOIN rf_blog_posts p ON p.id=pt.post_id "
        "WHERE p.owner_id=? AND t.owner_id=? "
        "AND p.id IN ("
        + placeholders
        + ") ORDER BY t.normalized",
        [owner_id, owner_id] + ids,
    )

    tags_by_post = {}

    for row in tag_rows:
        tags_by_post.setdefault(
            row["post_id"],
            [],
        ).append(row["name"])

    # Preserve the ordering returned by the search helper.
    for result in rows:
        post = posts.get(result["id"])

        if post is None:
            continue

        post_id = post["id"]
        prefix = f"rbl_article_{owner_id}_{post_id}"

        with st.container(border=True):
            st.subheader(post["title"])

            dates = (
                f"Article #{post_id}"
                f" | Created: {post['created_at']}"
            )

            if post.get("updated_at"):
                dates += (
                    f" | Updated: {post['updated_at']}"
                )

            st.caption(dates)

            template = templates.get(
                post["template_id"]
            )

            if template:
                st.caption(_rf_label(template))

            else:
                st.caption(
                    "Associated race template is unavailable."
                )

            article_tags = tags_by_post.get(
                post_id,
                [],
            )

            if article_tags:
                st.caption(
                    "Tags: "
                    + json.dumps(
                        article_tags,
                        ensure_ascii=False,
                    )
                )

            _bt_show(post)
            body = post.get("body") or ""

            if len(body) <= 500:
                st.markdown(
                    body,
                    unsafe_allow_html=False,
                )

            else:
                # A plain-text preview avoids broken Markdown
                # caused by cutting a link or formatting token.
                st.text(
                    body[:500].rstrip() + "…"
                )

                if st.checkbox(
                    "Read full article",
                    key=prefix + "_full",
                ):
                    st.markdown(
                        body,
                        unsafe_allow_html=False,
                    )

            if st.checkbox(
                "Show images",
                key=prefix + "_images",
            ):
                images = _rf_rows(
                    "SELECT filename,image_data "
                    "FROM rf_blog_images "
                    "WHERE owner_id=? AND post_id=? "
                    "ORDER BY id",
                    (owner_id, post_id),
                )

                if not images:
                    st.caption(
                        "This article has no images."
                    )

                for image in images:
                    st.image(
                        bytes(image["image_data"]),
                        caption=image["filename"],
                    )

            if st.checkbox(
                "Edit this article",
                key=prefix + "_edit",
            ):
                _rb_edit_article(
                    owner_id,
                    post,
                    templates,
                )

            if st.checkbox("Ticket log", key=prefix + "_tickets"):
                _tk_article_panel(owner_id, post, templates.get(post["template_id"]))

    _rbl_navigation(
        owner_id,
        page,
        total_pages,
        "bottom",
    )

def _rt_fields():
    return (
        "race_name_id",
        "race_date",
        "program_number",
        "distance",
        "number_of_horses",
        "race_class_id",
        "venue_id",
    )


def _rt_current(conn, owner_id, template_id, expected):
    found = conn.execute(
        "SELECT * FROM rf_race_templates "
        "WHERE owner_id=? AND id=?",
        (owner_id, template_id),
    ).fetchone()

    if found is None:
        raise ValueError("This template is unavailable.")

    current = dict(found)

    if any(
        current.get(key) != expected.get(key)
        for key in _rt_fields()
    ):
        raise ValueError(
            "This template changed after the editor was opened. "
            "Your changes were not saved. "
            "Reload the stored template first."
        )

    return current


# BATCH_UPDATE_RACE_TEMPLATE_V1
def _rtb_apply(conn, owner_id, expected, race_name_id, race_date, program, distance, horses, class_id, venue_id):
    old_date = parse_race_date(expected.get("race_date"))
    new_date = race_date.isoformat()
    st.session_state[f"rtb_count_{owner_id}"] = 0
    if old_date is None:
        return 0
    candidates = conn.execute(
        "SELECT id, horse_id, date_of_race, previous_race_date, interval_days FROM checklists "
        "WHERE owner_id=? AND race_name_id=? AND program_number=?",
        (owner_id, expected.get("race_name_id"), expected.get("program_number")),
    ).fetchall()
    matched = [row for row in candidates if parse_race_date(row["date_of_race"]) == old_date]
    if not matched:
        return 0
    date_changed = old_date.isoformat() != new_date
    if date_changed:
        matched_ids = {row["id"] for row in matched}
        blocked = []
        for horse_id in {row["horse_id"] for row in matched if row["horse_id"] is not None}:
            others = conn.execute(
                "SELECT id, date_of_race FROM checklists WHERE owner_id=? AND horse_id=?", (owner_id, horse_id)
            ).fetchall()
            if any(other["id"] not in matched_ids and parse_race_date(other["date_of_race"]) == race_date
                   for other in others):
                found = conn.execute("SELECT horse_name FROM horses WHERE owner_id=? AND id=?", (owner_id, horse_id)).fetchone()
                blocked.append(found["horse_name"] if found else f"horse #{horse_id}")
        if blocked:
            raise ValueError(
                f"These horses already have a record on {new_date}: {', '.join(sorted(blocked))}. "
                "No template or horse record was changed."
            )
    for row in matched:
        interval = calculate_interval_days(new_date, row["previous_race_date"]) if date_changed else row["interval_days"]
        conn.execute(
            "UPDATE checklists SET race_name_id=?, date_of_race=?, program_number=?, distance=?, number_of_horses=?, "
            "race_class_id=?, venue_id=?, interval_days=? WHERE owner_id=? AND id=?",
            (race_name_id, new_date, int(program), int(distance), int(horses), class_id, venue_id, interval, owner_id, row["id"]),
        )
    st.session_state[f"rtb_count_{owner_id}"] = len(matched)
    return len(matched)


def _rtb_notice(owner_id):
    count = st.session_state.pop(f"rtb_count_{owner_id}", 0)
    if not count:
        return " No horse records used this template."
    return f" {count} horse record(s) using this template were updated as well."


def _rt_update(
    owner_id,
    template_id,
    expected,
    race_name_id,
    new_name,
    race_date,
    program,
    distance,
    horses,
    class_id,
    venue_id,
):
    if venue_id is None:
        raise ValueError("Select a venue.")

    if not date(1980, 1, 1) <= race_date <= date(2100, 12, 31):
        raise ValueError(
            "Race date must be between 1980 and 2100."
        )

    if not (
        1 <= int(program) <= 12
        and 1 <= int(distance) <= 5000
        and 1 <= int(horses) <= 18
    ):
        raise ValueError(
            "Program, distance, or number of horses "
            "is outside the supported range."
        )

    conn = _rf_db()

    try:
        conn.execute("BEGIN IMMEDIATE")

        try:
            _rt_current(
                conn,
                owner_id,
                template_id,
                expected,
            )

            if not conn.execute(
                "SELECT 1 FROM venues "
                "WHERE owner_id=? AND id=?",
                (owner_id, venue_id),
            ).fetchone():
                raise ValueError(
                    "The selected venue is unavailable "
                    "for this account."
                )

            if class_id is not None and not conn.execute(
                "SELECT 1 FROM race_classes "
                "WHERE owner_id=? AND id=?",
                (owner_id, class_id),
            ).fetchone():
                raise ValueError(
                    "The selected race class is unavailable "
                    "for this account."
                )

            if race_name_id is None:
                name = str(new_name or "").strip()

                if not name or len(name) > 200:
                    raise ValueError(
                        "Enter a new race name of 1–200 characters."
                    )

                existing = conn.execute(
                    "SELECT id FROM race_names "
                    "WHERE owner_id=? "
                    "AND RF_CASEFOLD(race_name)=RF_CASEFOLD(?)",
                    (owner_id, name),
                ).fetchone()

                if existing:
                    race_name_id = existing["id"]

                else:
                    race_name_id = conn.execute(
                        "INSERT INTO race_names(owner_id,race_name) "
                        "VALUES (?,?)",
                        (owner_id, name),
                    ).lastrowid

            elif not conn.execute(
                "SELECT 1 FROM race_names "
                "WHERE owner_id=? AND id=?",
                (owner_id, race_name_id),
            ).fetchone():
                raise ValueError(
                    "The selected race name is unavailable "
                    "for this account."
                )

            conn.execute("""
                UPDATE rf_race_templates
                SET race_name_id=?,
                    race_date=?,
                    program_number=?,
                    distance=?,
                    number_of_horses=?,
                    race_class_id=?,
                    venue_id=?
                WHERE owner_id=? AND id=?
            """, (
                race_name_id,
                race_date.isoformat(),
                int(program),
                int(distance),
                int(horses),
                class_id,
                venue_id,
                owner_id,
                template_id,
            ))

            _rtb_apply(conn, owner_id, expected, race_name_id, race_date, program, distance, horses, class_id, venue_id)
            conn.commit()

        except Exception:
            conn.rollback()
            raise

    finally:
        conn.close()


def _rt_delete(owner_id, template_id, expected):
    conn = _rf_db()

    try:
        conn.execute("BEGIN IMMEDIATE")

        try:
            _rt_current(
                conn,
                owner_id,
                template_id,
                expected,
            )

            if conn.execute(
                "SELECT 1 FROM rf_blog_posts "
                "WHERE template_id=? LIMIT 1",
                (template_id,),
            ).fetchone():
                raise ValueError(
                    "This template is linked to a blog article "
                    "and cannot be deleted. Edit the linked articles "
                    "and select another template first."
                )

            cursor = conn.execute(
                "DELETE FROM rf_race_templates "
                "WHERE owner_id=? AND id=?",
                (owner_id, template_id),
            )

            if cursor.rowcount != 1:
                raise ValueError(
                    "This template is unavailable."
                )

            conn.commit()

        except Exception:
            conn.rollback()
            raise

    finally:
        conn.close()


def _rt_reload(owner_id, template_id):
    st.session_state.pop(
        f"rt_snapshot_{owner_id}_{template_id}",
        None,
    )

    key = f"rt_generation_{owner_id}_{template_id}"

    st.session_state[key] = (
        st.session_state.get(key, 0) + 1
    )


def _rt_manage(owner_id):
    _rtn_require_native()
    st.markdown('---')
    st.subheader('Edit or Delete Race Templates')
    notice = st.session_state.pop(f'rt_notice_{owner_id}', None)
    if notice:
        st.success(notice)
    rows = _rf_templates(owner_id)
    if not rows:
        st.info('No race templates are registered.')
        return
    lookup = {row['id']: row for row in rows}
    selected = st.selectbox('Template to edit or delete', list(lookup), format_func=lambda value: f'#{value} | {_rf_label(lookup[value])}', key=f'rt_selected_{owner_id}')
    current = lookup[selected]
    snapshot_key = f'rt_snapshot_{owner_id}_{selected}'
    if snapshot_key not in st.session_state:
        st.session_state[snapshot_key] = dict(current)
    saved = st.session_state[snapshot_key]
    st.button('Reload Stored Template', key=f'rt_reload_{owner_id}_{selected}', on_click=_rt_reload, args=(owner_id, selected), help="Discard the editor's unsaved fields and load the current template.")
    if any((current.get(key) != saved.get(key) for key in _rt_fields())):
        st.warning('The stored template changed. Reload it before saving or deleting.')
    generation = st.session_state.get(f'rt_generation_{owner_id}_{selected}', 0)
    prefix = f'rt_edit_{owner_id}_{selected}_{generation}'
    names = {row['id']: row['race_name'] for row in get_user_race_names(owner_id)}
    venues = {row['id']: row['venue_name'] for row in get_user_venues(owner_id)}
    class_ids, class_labels = _rf_class_options(owner_id)
    classes = dict(zip(class_ids, class_labels))
    name_ids = [None] + list(names)
    venue_ids = [None] + list(venues)
    initial_name = saved.get('race_name_id') if saved.get('race_name_id') in names else None
    initial_venue = saved.get('venue_id') if saved.get('venue_id') in venues else None
    initial_class = saved.get('race_class_id') if saved.get('race_class_id') in classes else None
    try:
        initial_date = date.fromisoformat(saved['race_date'])
    except (ValueError, TypeError):
        initial_date = date.today()
        st.warning('The stored date is invalid. Choose the correct date before saving.')
    initial_date = max(date(1980, 1, 1), min(date(2100, 12, 31), initial_date))
    st.caption('Edits preserve the template ID and its blog links. Saving also updates every horse record that uses this template (same race name, date and program number): race name, date, program number, distance, number of horses, race class and venue. Choosing a different race name does not rename the shared Race Names entry.')
    with st.form(prefix):
        name_id, new_name = _rtn_input(owner_id, prefix + '_race_name', initial_name)
        venue_id = st.selectbox('Venue', venue_ids, index=venue_ids.index(initial_venue), format_func=lambda value: '(Select a venue)' if value is None else venues[value], key=prefix + '_venue')
        race_date = st.date_input('Race date', value=initial_date, min_value=date(1980, 1, 1), max_value=date(2100, 12, 31), key=prefix + '_date')
        program = st.number_input('Program number', min_value=1, max_value=12, value=max(1, min(12, int(saved.get('program_number') or 1))), key=prefix + '_program')
        distance = st.number_input('Distance (meters)', min_value=1, max_value=5000, value=max(1, min(5000, int(saved.get('distance') or 1600))), step=100, key=prefix + '_distance')
        horses = st.number_input('Number of horses', min_value=1, max_value=18, value=max(1, min(18, int(saved.get('number_of_horses') or 18))), key=prefix + '_horses')
        class_id = st.selectbox('Race class', class_ids, index=class_ids.index(initial_class), format_func=lambda value: classes[value], key=prefix + '_class')
        submit = st.form_submit_button('Save Template Changes')
    if submit:
        try:
            _rt_update(owner_id, selected, saved, name_id, new_name, race_date, program, distance, horses, class_id, venue_id)
        except sqlite3.IntegrityError:
            st.error('Changes were not saved. Another template may already use that race name, date, and program number, or a referenced item is unavailable. No other template was overwritten.')
        except (ValueError, sqlite3.Error) as error:
            st.error(f'Changes were not saved: {error}')
        else:
            _rt_reload(owner_id, selected)
            st.session_state[f'rt_notice_{owner_id}'] = f'Template #{selected} updated.'
            st.session_state[f'rt_notice_{owner_id}'] += _rtb_notice(owner_id)
            st.rerun()
    with st.expander('Delete Selected Template', expanded=False):
        linked = _rf_rows('SELECT COUNT(*) AS n FROM rf_blog_posts WHERE template_id=?', (selected,))[0]['n']
        if linked:
            st.warning(f'This template has {linked} linked blog article(s). Move those articles to another template before deleting it.')
        st.caption('Deletion removes only this saved template. It does not delete checklists, race names, venues, classes, articles, tags, or images.')
        confirmed = st.checkbox(f'Permanently delete template #{selected}', key=prefix + '_confirm_delete')
        if st.button('Delete Template Permanently', key=prefix + '_delete', disabled=not confirmed or bool(linked)):
            try:
                _rt_delete(owner_id, selected, saved)
            except (ValueError, sqlite3.Error) as error:
                st.error(f'Template was not deleted: {error}')
            else:
                _rt_reload(owner_id, selected)
                st.session_state[f'rt_notice_{owner_id}'] = f'Template #{selected} deleted.'
                st.rerun()


def _rb_migrate():
    conn = _rf_db()
    try:
        conn.execute("BEGIN IMMEDIATE")
        try:
            columns = {
                row["name"]
                for row in conn.execute(
                    "PRAGMA table_info(rf_blog_posts)"
                )
            }

            if not columns:
                raise RuntimeError(
                    "Race-blog tables are missing. "
                    "Install the race-feature update first."
                )

            if "revision" not in columns:
                conn.execute(
                    "ALTER TABLE rf_blog_posts "
                    "ADD COLUMN revision INTEGER NOT NULL DEFAULT 0"
                )

            if "updated_at" not in columns:
                conn.execute(
                    "ALTER TABLE rf_blog_posts "
                    "ADD COLUMN updated_at TEXT"
                )

            conn.commit()

        except Exception:
            conn.rollback()
            raise

    finally:
        conn.close()


def _rb_tags(values):
    # Strings are treated as newline-separated, never comma-separated.
    if isinstance(values, str):
        values = values.splitlines()

    result = {}

    for value in values or []:
        tag = str(value).strip()

        if not tag:
            continue

        if "\n" in tag or "\r" in tag:
            raise ValueError("Each tag must occupy a single line.")

        if len(tag) > 60:
            raise ValueError(
                "Each tag must be 60 characters or fewer."
            )

        result.setdefault(tag.casefold(), tag)

    if len(result) > 20:
        raise ValueError("Use no more than 20 tags.")

    return result


def _rb_tag_options(owner_id):
    rows = _rf_rows("""
        SELECT DISTINCT t.name, t.normalized
        FROM rf_blog_tags t
        JOIN rf_blog_post_tags pt ON pt.tag_id = t.id
        JOIN rf_blog_posts p ON p.id = pt.post_id
        WHERE t.owner_id = ? AND p.owner_id = ?
        ORDER BY t.normalized
    """, (owner_id, owner_id))

    return [row["name"] for row in rows]


def _rb_tag_input(owner_id, label, key, initial=None):
    import inspect

    initial = list(_rb_tags(initial or []).values())
    options = {}

    for value in _rb_tag_options(owner_id) + initial:
        options.setdefault(value.casefold(), value)

    # Keep the initial spelling in the available/default selections.
    for value in initial:
        options[value.casefold()] = value

    available = list(options.values())

    try:
        parameters = inspect.signature(
            st.multiselect
        ).parameters
    except (TypeError, ValueError):
        parameters = {}

    if "accept_new_options" in parameters:
        kwargs = {
            "label": label,
            "options": available,
            "default": initial,
            "key": key,
            "accept_new_options": True,
            "max_selections": 20,
            "help": (
                "Type a tag and press Enter to add it. "
                "Use the x on a tag to remove it. "
                "Commas are not separators."
            ),
        }

        # Avoid Enter accidentally selecting all matching options
        # on versions that provide this setting.
        if "select_all" in parameters:
            kwargs["select_all"] = False

        return st.multiselect(**kwargs)

    text = st.text_area(
        label + " — one tag per line",
        value="\n".join(initial),
        key=key,
        height=100,
        help=(
            "Press Enter after each tag. "
            "Each nonempty line becomes one tag. "
            "Commas are not separators."
        ),
    )

    return [
        line.strip()
        for line in text.splitlines()
        if line.strip()
    ]


def _rb_post_tags(owner_id, post_id):
    rows = _rf_rows("""
        SELECT t.name
        FROM rf_blog_post_tags pt
        JOIN rf_blog_tags t ON t.id = pt.tag_id
        JOIN rf_blog_posts p ON p.id = pt.post_id
        WHERE p.owner_id = ?
          AND p.id = ?
          AND t.owner_id = ?
        ORDER BY t.normalized
    """, (owner_id, post_id, owner_id))

    return [row["name"] for row in rows]


def _rb_image_metadata(owner_id, post_id):
    return _rf_rows("""
        SELECT id, filename, mime_type,
               length(image_data) AS byte_count
        FROM rf_blog_images
        WHERE owner_id = ? AND post_id = ?
        ORDER BY id
    """, (owner_id, post_id))


def _rb_save(
    owner_id,
    template_id,
    title,
    body,
    tag_values,
    uploads,
    post_id=None,
    expected_revision=None,
    remove_image_ids=None,
):
    title = str(title or "").strip()
    body = str(body or "").strip()

    if not title or len(title) > 200:
        raise ValueError(
            "Enter an article title of 1–200 characters."
        )

    if not body or len(body) > 200_000:
        raise ValueError(
            "Enter article text of 1–200,000 characters."
        )

    tags = _rb_tags(tag_values)
    removals = set(remove_image_ids or [])

    if any(
        isinstance(value, bool) or not isinstance(value, int)
        for value in removals
    ):
        raise ValueError("Invalid image selection.")

    if post_id is not None:
        existing = _rf_rows(
            "SELECT id FROM rf_blog_posts "
            "WHERE owner_id = ? AND id = ?",
            (owner_id, post_id),
        )

        if not existing:
            raise ValueError(
                "The article is unavailable for this account."
            )

        if expected_revision is None:
            raise ValueError(
                "The article revision is missing. Reload the article."
            )

    elif removals:
        raise ValueError(
            "Images cannot be removed from an unsaved article."
        )

    # Reuse the existing image validation/normalization.
    prepared_images = _rf_images(list(uploads or []))

    # Validates ownership of the associated template.
    _rf_template(owner_id, template_id)

    conn = _rf_db()

    try:
        with conn:
            if not conn.execute(
                "SELECT 1 FROM rf_race_templates "
                "WHERE owner_id = ? AND id = ?",
                (owner_id, template_id),
            ).fetchone():
                raise ValueError(
                    "The selected race template is unavailable."
                )

            if post_id is None:
                cursor = conn.execute("""
                    INSERT INTO rf_blog_posts(
                        owner_id, template_id, title, body,
                        revision, updated_at
                    )
                    VALUES (?, ?, ?, ?, 0, NULL)
                """, (
                    owner_id,
                    template_id,
                    title,
                    body,
                ))

                saved_id = cursor.lastrowid
                old_images = []

            else:
                cursor = conn.execute("""
                    UPDATE rf_blog_posts
                    SET template_id = ?,
                        title = ?,
                        body = ?,
                        updated_at = CURRENT_TIMESTAMP,
                        revision = revision + 1
                    WHERE owner_id = ?
                      AND id = ?
                      AND revision = ?
                """, (
                    template_id,
                    title,
                    body,
                    owner_id,
                    post_id,
                    int(expected_revision),
                ))

                if cursor.rowcount != 1:
                    raise ValueError(
                        "This article changed after you opened the editor. "
                        "Your changes were not saved. Copy any text you "
                        "want to keep, then click Reload Stored Article."
                    )

                saved_id = post_id

                old_images = [
                    dict(row)
                    for row in conn.execute("""
                        SELECT id, length(image_data) AS byte_count
                        FROM rf_blog_images
                        WHERE owner_id = ? AND post_id = ?
                    """, (owner_id, saved_id))
                ]

            valid_image_ids = {
                row["id"] for row in old_images
            }

            if not removals.issubset(valid_image_ids):
                raise ValueError(
                    "An image selected for removal is unavailable."
                )

            retained_images = [
                row
                for row in old_images
                if row["id"] not in removals
            ]

            if len(retained_images) + len(prepared_images) > 6:
                raise ValueError(
                    "An article can contain at most six images. "
                    "Select existing images for removal before "
                    "adding more."
                )

            retained_bytes = sum(
                row["byte_count"] or 0
                for row in retained_images
            )

            new_bytes = sum(
                len(data)
                for _, _, data in prepared_images
            )

            if retained_bytes + new_bytes > 20 * 1024 * 1024:
                raise ValueError(
                    "Combined stored images for this article "
                    "must not exceed 20 MB."
                )

            # Replace only this article's tag associations.
            conn.execute(
                "DELETE FROM rf_blog_post_tags WHERE post_id = ?",
                (saved_id,),
            )

            for normalized, name in tags.items():
                conn.execute("""
                    INSERT INTO rf_blog_tags(
                        owner_id, name, normalized
                    )
                    VALUES (?, ?, ?)
                    ON CONFLICT(owner_id, normalized) DO NOTHING
                """, (owner_id, name, normalized))

                tag_id = conn.execute(
                    "SELECT id FROM rf_blog_tags "
                    "WHERE owner_id = ? AND normalized = ?",
                    (owner_id, normalized),
                ).fetchone()["id"]

                conn.execute(
                    "INSERT INTO rf_blog_post_tags(post_id, tag_id) "
                    "VALUES (?, ?)",
                    (saved_id, tag_id),
                )

            for image_id in removals:
                conn.execute(
                    "DELETE FROM rf_blog_images "
                    "WHERE owner_id = ? AND post_id = ? AND id = ?",
                    (owner_id, saved_id, image_id),
                )

            for filename, mime, data in prepared_images:
                conn.execute("""
                    INSERT INTO rf_blog_images(
                        owner_id, post_id, filename,
                        mime_type, image_data
                    )
                    VALUES (?, ?, ?, ?, ?)
                """, (
                    owner_id,
                    saved_id,
                    filename,
                    mime,
                    sqlite3.Binary(data),
                ))

        return saved_id

    finally:
        conn.close()


def _rb_search(owner_id, query, tag_values, page=1):
    required_tags = _rb_tags(tag_values)
    clauses = ["p.owner_id = ?"]
    parameters = [owner_id]
    query = str(query or "").strip()

    if query:
        clauses.append("""
            (
                instr(
                    RF_CASEFOLD(p.title || ' ' || p.body),
                    RF_CASEFOLD(?)
                ) > 0
                OR EXISTS (
                    SELECT 1
                    FROM rf_blog_post_tags pt
                    JOIN rf_blog_tags t ON t.id = pt.tag_id
                    WHERE pt.post_id = p.id
                      AND t.owner_id = p.owner_id
                      AND instr(t.normalized, RF_CASEFOLD(?)) > 0
                )
            )
        """)

        parameters.extend([query, query])

    for normalized in required_tags:
        clauses.append("""
            EXISTS (
                SELECT 1
                FROM rf_blog_post_tags pt
                JOIN rf_blog_tags t ON t.id = pt.tag_id
                WHERE pt.post_id = p.id
                  AND t.owner_id = p.owner_id
                  AND t.normalized = ?
            )
        """)

        parameters.append(normalized)

    _bt_filter_clauses(owner_id, clauses)
    where = " AND ".join(clauses)

    count = _rf_rows(
        "SELECT COUNT(*) AS n FROM rf_blog_posts p WHERE " + where,
        parameters,
    )[0]["n"]

    rows = _rf_rows(
        "SELECT p.id, p.title, p.created_at, p.updated_at "
        "FROM rf_blog_posts p WHERE "
        + where
        + " ORDER BY p.id DESC LIMIT 20 OFFSET ?",
        parameters + [max(0, int(page) - 1) * 20],
    )

    return count, rows


def _rb_reload_editor(owner_id, post_id):
    st.session_state.pop(
        f"rb_edit_snapshot_{owner_id}_{post_id}",
        None,
    )

    generation_key = f"rb_edit_generation_{owner_id}_{post_id}"

    st.session_state[generation_key] = (
        st.session_state.get(generation_key, 0) + 1
    )


def _rb_edit_article(owner_id, post, templates):
    post_id = post["id"]
    snapshot_key = f"rb_edit_snapshot_{owner_id}_{post_id}"

    if snapshot_key not in st.session_state:
        st.session_state[snapshot_key] = {
            "revision": int(post["revision"]),
            "title": post["title"],
            "body": post["body"],
            "template_id": post["template_id"],
            "tags": _rb_post_tags(owner_id, post_id),
        }

    snapshot = st.session_state[snapshot_key]

    st.button(
        "Reload Stored Article",
        key=f"rb_reload_article_{owner_id}_{post_id}",
        on_click=_rb_reload_editor,
        args=(owner_id, post_id),
        help=(
            "Discard this editor's unsaved fields and reload "
            "the stored article on the next render."
        ),
    )

    if int(post["revision"]) != snapshot["revision"]:
        st.warning(
            "The stored article has changed since this editor "
            "was opened. Copy any unsaved text you want to retain, "
            "then reload before saving."
        )

    if not templates:
        st.info(
            "A race template is required to save an article."
        )
        return

    template_ids = list(templates)
    initial_template = snapshot["template_id"]

    if initial_template not in templates:
        initial_template = template_ids[0]
        st.warning(
            "The original race template is unavailable. "
            "Choose a replacement before saving."
        )

    generation = st.session_state.get(
        f"rb_edit_generation_{owner_id}_{post_id}",
        0,
    )

    prefix = (
        f"rb_edit_{owner_id}_{post_id}_"
        f"{snapshot['revision']}_{generation}"
    )

    image_rows = _rb_image_metadata(owner_id, post_id)
    image_lookup = {
        row["id"]: row for row in image_rows
    }

    with st.form(prefix):
        template_id = st.selectbox(
            "Race template",
            template_ids,
            index=template_ids.index(initial_template),
            format_func=lambda value: _rf_label(templates[value]),
            key=prefix + "_template",
        )

        title = st.text_input(
            "Article title",
            value=snapshot["title"],
            max_chars=200,
            key=prefix + "_title",
        )

        body = st.text_area(
            "Article text — Markdown supported",
            value=snapshot["body"],
            max_chars=200_000,
            height=320,
            key=prefix + "_body",
        )

        tags = _rb_tag_input(
            owner_id,
            "Tags — type a tag and press Enter",
            prefix + "_tags",
            snapshot["tags"],
        )

        edit_bet_amount = st.number_input("Bet amount (¥) — optional", min_value=0, max_value=1000000000, value=_bt_int(post.get("bet_amount")), step=100, key=prefix + "_bet")
        edit_return_amount = st.number_input("Return received (¥) — total paid back, 0 if you lost", min_value=0, max_value=1000000000, value=_bt_int(post.get("return_amount")), step=100, key=prefix + "_return")
        removals = st.multiselect(
            "Existing images to remove — leave empty to keep all",
            list(image_lookup),
            format_func=lambda value: (
                f"#{value} — {image_lookup[value]['filename']}"
            ),
            key=prefix + "_remove_images",
        )

        uploads = st.file_uploader(
            "Add images — existing images are kept unless selected above",
            type=["jpg", "jpeg", "png", "webp"],
            accept_multiple_files=True,
            key=prefix + "_uploads",
        )

        st.caption(
            "Maximum six stored images per article, 20 MB combined. "
            "New image uploads must be 5 MB or smaller each."
        )

        save = st.form_submit_button("Save Article Changes")

    if save:
        try:
            _bt_save(
                _rb_save,
                edit_bet_amount,
                edit_return_amount,
                owner_id,
                template_id,
                title,
                body,
                tags,
                uploads,
                post_id=post_id,
                expected_revision=snapshot["revision"],
                remove_image_ids=removals,
            )

        except Exception as error:
            st.error(f"Changes were not saved: {error}")

        else:
            _rb_reload_editor(owner_id, post_id)

            st.session_state[
                f"rb_blog_notice_{owner_id}"
            ] = f"Article #{post_id} updated."

            st.rerun()


# RACE_BLOG_BETS_V1
def _bt_ensure_columns():
    conn = _rf_db()
    try:
        columns = {row["name"] for row in conn.execute("PRAGMA table_info(rf_blog_posts)")}
        for name in ("bet_amount", "return_amount"):
            if name not in columns:
                conn.execute(f"ALTER TABLE rf_blog_posts ADD COLUMN {name} INTEGER")
        conn.commit()
    finally:
        conn.close()


def _bt_int(value):
    if value is None or isinstance(value, bool):
        return None
    try:
        number = int(round(float(value)))
    except (TypeError, ValueError):
        return None
    return number if number >= 0 else None


def _bt_save(function, bet, ret, *args, **kwargs):
    saved_id = function(*args, **kwargs)
    try:
        _bt_ensure_columns()
        owner_id = args[0] if args else kwargs.get("owner_id")
        conn = _rf_db()
        try:
            with conn:
                conn.execute("UPDATE rf_blog_posts SET bet_amount = ?, return_amount = ? WHERE owner_id = ? AND id = ?",
                             (_bt_int(bet), _bt_int(ret), owner_id, saved_id))
        finally:
            conn.close()
    except Exception as error:
        st.warning(f"The article was saved, but the bet amounts could not be saved: {error}")
    return saved_id


def _bt_result(bet, ret):
    if bet is None or ret is None:
        return None
    if ret == 0:
        label, colour = "Lose", "red"
    elif ret > bet:
        label, colour = "Win", "green"
    elif ret == bet:
        label, colour = "Break even (hit, no profit)", "gray"
    else:
        label, colour = "Win, but lost money", "orange"
    return label, colour, ret - bet


def _bt_money(value, signed=False):
    sign = "+" if signed and value > 0 else ("-" if value < 0 else "")
    return f"{sign}¥{abs(value):,}"


def _bt_show(post):
    bet, ret = _bt_int(post.get("bet_amount")), _bt_int(post.get("return_amount"))
    if bet is None and ret is None:
        return
    palette = {
        "Win": ("#dcfce7", "#166534", "#22c55e"),
        "Lose": ("#fee2e2", "#991b1b", "#ef4444"),
        "Win, but lost money": ("#ffedd5", "#9a3412", "#f97316"),
        "Break even (hit, no profit)": ("#e2e8f0", "#334155", "#64748b"),
    }
    result = _bt_result(bet, ret)
    if result is None:
        background, colour, accent = "#e0f2fe", "#075985", "#38bdf8"
        title = "Result not entered yet" if bet is not None else "Return recorded"
        detail = f"Bet {_bt_money(bet)}" if bet is not None else f"Return {_bt_money(ret)}"
    else:
        label, _, net = result
        background, colour, accent = palette[label]
        title = f"Result: {label}"
        roi = f" ({net / bet:+.0%})" if bet else ""
        detail = f"Bet {_bt_money(bet)} · Return {_bt_money(ret)} · Net {_bt_money(net, True)}{roi}"
    st.markdown(
        f'<div style="background:{background};color:{colour};border-left:6px solid {accent};border-radius:8px;'
        f'padding:10px 14px;margin:6px 0;line-height:1.5"><div style="font-size:1.25rem;font-weight:800">{title}</div>'
        f'<div style="font-size:0.95rem;font-weight:600">{detail}</div></div>',
        unsafe_allow_html=True,
    )


_BT_RESULT_CONDITIONS = {
    "Win": "(p.bet_amount IS NOT NULL AND p.return_amount IS NOT NULL AND p.return_amount > p.bet_amount)",
    "Lose": "(p.bet_amount IS NOT NULL AND p.return_amount = 0)",
    "Win, but lost money": "(p.bet_amount IS NOT NULL AND p.return_amount > 0 AND p.return_amount < p.bet_amount)",
    "Break even (hit, no profit)": "(p.bet_amount IS NOT NULL AND p.return_amount > 0 AND p.return_amount = p.bet_amount)",
    "Result not entered": "(p.bet_amount IS NOT NULL AND p.return_amount IS NULL)",
    "No bet recorded": "(p.bet_amount IS NULL)",
}


def _bt_filter_widget(owner_id):
    st.multiselect("Filter by bet result", list(_BT_RESULT_CONDITIONS), key=f"rbl_result_filter_{owner_id}",
                   placeholder="All articles",
                   help="Show only articles whose Win / Lose result matches. Leave empty to show every article.")


def _bt_filter_clauses(owner_id, clauses):
    selected = [name for name in (st.session_state.get(f"rbl_result_filter_{owner_id}") or []) if name in _BT_RESULT_CONDITIONS]
    if selected:
        _bt_ensure_columns()
        clauses.append("(" + " OR ".join(_BT_RESULT_CONDITIONS[name] for name in selected) + ")")

# RACE_BLOG_TICKET_LOG_V1
def _tk_ensure_schema():
    conn = _rf_db()
    try:
        with conn:
            conn.execute("""CREATE TABLE IF NOT EXISTS rb_ticket_types (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                owner_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                normalized TEXT NOT NULL,
                UNIQUE(owner_id, normalized))""")
            conn.execute("""CREATE TABLE IF NOT EXISTS rb_tickets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                owner_id INTEGER NOT NULL,
                post_id INTEGER NOT NULL REFERENCES rf_blog_posts(id),
                ticket_type_id INTEGER NOT NULL REFERENCES rb_ticket_types(id),
                amount INTEGER NOT NULL CHECK(amount >= 0),
                return_amount INTEGER NOT NULL CHECK(return_amount >= 0),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)""")
            conn.execute("""CREATE TABLE IF NOT EXISTS rb_ticket_selections (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticket_id INTEGER NOT NULL REFERENCES rb_tickets(id),
                position INTEGER NOT NULL,
                horse_number INTEGER NOT NULL CHECK(horse_number BETWEEN 1 AND 99),
                horse_id INTEGER REFERENCES horses(id))""")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_rb_tickets_post ON rb_tickets(owner_id, post_id)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_rb_ticket_selections_ticket ON rb_ticket_selections(ticket_id)")
            if "odds" not in {row["name"] for row in conn.execute("PRAGMA table_info(rb_tickets)")}:
                conn.execute("ALTER TABLE rb_tickets ADD COLUMN odds REAL")
    finally:
        conn.close()


def _tk_ticket_type_names(owner_id):
    return [row["name"] for row in _rf_rows("SELECT name FROM rb_ticket_types WHERE owner_id = ? ORDER BY name", (owner_id,))]


def _tk_horse_names(owner_id):
    return [row["horse_name"] for row in _rf_rows("SELECT horse_name FROM horses WHERE owner_id = ? ORDER BY horse_name", (owner_id,))]


def _tk_money(value, signed=False):
    sign = "+" if signed and value > 0 else ("-" if value < 0 else "")
    return f"{sign}¥{abs(int(value)):,}"


def _tk_result(amount, returned):
    if returned == 0:
        return "Lose", "red"
    if returned > amount:
        return "Win", "green"
    if returned == amount:
        return "Break even", "gray"
    return "Win, but lost money", "orange"


def _tk_save(owner_id, post_id, type_name, selections, amount, returned, odds=None):
    type_name = " ".join(str(type_name or "").split())
    if not type_name or len(type_name) > 40:
        raise ValueError("Enter a ticket type of 1-40 characters.")
    if isinstance(amount, bool) or amount is None or int(amount) != amount or not 0 < int(amount) <= 1_000_000_000:
        raise ValueError("Enter a bet amount above 0.")
    if isinstance(returned, bool) or returned is None or int(returned) != returned or not 0 <= int(returned) <= 1_000_000_000:
        raise ValueError("Enter the return received. Enter 0 if the ticket lost.")
    amount, returned = int(amount), int(returned)
    if odds is not None:
        if isinstance(odds, bool) or not 1.0 <= float(odds) <= 100000:
            raise ValueError("Odds must be between 1.0 and 100000, or left empty.")
        odds = round(float(odds), 1)
    cleaned = []
    for number, horse_name in selections:
        if number is None or int(number) != number or not 1 <= int(number) <= 99:
            raise ValueError("Every selection needs a horse number.")
        horse_name = " ".join(str(horse_name or "").split())
        if len(horse_name) > 100:
            raise ValueError("A horse name must be 100 characters or fewer.")
        cleaned.append((int(number), horse_name))
    if not cleaned:
        raise ValueError("Add at least one horse number.")
    _tk_ensure_schema()
    conn = _rf_db()
    try:
        with conn:
            post = conn.execute(
                "SELECT t.number_of_horses AS n FROM rf_blog_posts p JOIN rf_race_templates t ON t.id = p.template_id "
                "WHERE p.owner_id = ? AND p.id = ?", (owner_id, post_id)).fetchone()
            if post is None:
                raise ValueError("The article is unavailable for this account.")
            if post["n"] and any(number > post["n"] for number, _ in cleaned):
                raise ValueError(f"This race has {post['n']} horses. Use horse numbers from 1 to {post['n']}.")
            normalized = type_name.casefold()
            conn.execute("INSERT INTO rb_ticket_types(owner_id, name, normalized) VALUES (?, ?, ?) "
                         "ON CONFLICT(owner_id, normalized) DO NOTHING", (owner_id, type_name, normalized))
            type_id = conn.execute("SELECT id FROM rb_ticket_types WHERE owner_id = ? AND normalized = ?",
                                   (owner_id, normalized)).fetchone()["id"]
            known = {str(row["horse_name"]).strip().casefold(): row["id"]
                     for row in conn.execute("SELECT id, horse_name FROM horses WHERE owner_id = ?", (owner_id,))}
            ticket_id = conn.execute(
                "INSERT INTO rb_tickets(owner_id, post_id, ticket_type_id, amount, return_amount, odds) VALUES (?, ?, ?, ?, ?, ?)",
                (owner_id, post_id, type_id, amount, returned, odds)).lastrowid
            for position, (number, horse_name) in enumerate(cleaned, 1):
                horse_id = None
                if horse_name:
                    horse_id = known.get(horse_name.casefold())
                    if horse_id is None:
                        horse_id = conn.execute("INSERT INTO horses(owner_id, horse_name) VALUES (?, ?)",
                                                (owner_id, horse_name)).lastrowid
                        known[horse_name.casefold()] = horse_id
                conn.execute("INSERT INTO rb_ticket_selections(ticket_id, position, horse_number, horse_id) VALUES (?, ?, ?, ?)",
                             (ticket_id, position, number, horse_id))
        return ticket_id
    finally:
        conn.close()


def _tk_delete(owner_id, ticket_id):
    conn = _rf_db()
    try:
        with conn:
            if conn.execute("SELECT 1 FROM rb_tickets WHERE owner_id = ? AND id = ?", (owner_id, ticket_id)).fetchone():
                conn.execute("DELETE FROM rb_ticket_selections WHERE ticket_id = ?", (ticket_id,))
                conn.execute("DELETE FROM rb_tickets WHERE owner_id = ? AND id = ?", (owner_id, ticket_id))
    finally:
        conn.close()


_TK_SELECT = """SELECT k.id, k.post_id, k.amount, k.return_amount, k.odds, k.created_at, tt.name AS ticket_type,
        p.title, t.race_date, t.program_number, t.distance, t.number_of_horses, v.venue_name, rn.race_name
    FROM rb_tickets k
    JOIN rb_ticket_types tt ON tt.id = k.ticket_type_id
    JOIN rf_blog_posts p ON p.id = k.post_id AND p.owner_id = k.owner_id
    JOIN rf_race_templates t ON t.id = p.template_id
    LEFT JOIN venues v ON v.id = t.venue_id AND v.owner_id = t.owner_id
    LEFT JOIN race_names rn ON rn.id = t.race_name_id AND rn.owner_id = t.owner_id"""


def _tk_attach_picks(tickets):
    ids = [row["id"] for row in tickets]
    picks = {}
    if ids:
        marks = ",".join("?" for _ in ids)
        for row in _rf_rows(
                "SELECT s.ticket_id, s.horse_number, h.horse_name FROM rb_ticket_selections s "
                "LEFT JOIN horses h ON h.id = s.horse_id WHERE s.ticket_id IN (" + marks + ") ORDER BY s.ticket_id, s.position", ids):
            text = str(row["horse_number"]) + (f" ({row['horse_name']})" if row["horse_name"] else "")
            picks.setdefault(row["ticket_id"], []).append(text)
    for row in tickets:
        row["picks"] = ", ".join(picks.get(row["id"], []))
    return tickets


def _tk_post_tickets(owner_id, post_id):
    _tk_ensure_schema()
    rows = _rf_rows(_TK_SELECT + " WHERE k.owner_id = ? AND k.post_id = ? ORDER BY k.id", (owner_id, post_id))
    return _tk_attach_picks(rows)


_TK_RESULT_CHOICES = ["All bets", "Winning bets (return above ¥0)", "Losing bets (return ¥0)",
                      "Net profit (return above bet)", "Net loss (return below bet)"]


def _tk_search_rows(owner_id, result=None, ticket_types=None, horse_number=None, horses_in_race=None,
                    distance=None, horse_text="", venues=None, odds_min=None, odds_max=None, limit=500):
    _tk_ensure_schema()
    clauses, args = ["k.owner_id = ?"], [owner_id]
    if result == _TK_RESULT_CHOICES[1]:
        clauses.append("k.return_amount > 0")
    elif result == _TK_RESULT_CHOICES[2]:
        clauses.append("k.return_amount = 0")
    elif result == _TK_RESULT_CHOICES[3]:
        clauses.append("k.return_amount > k.amount")
    elif result == _TK_RESULT_CHOICES[4]:
        clauses.append("k.return_amount < k.amount")
    if ticket_types:
        clauses.append("tt.name IN (" + ",".join("?" for _ in ticket_types) + ")")
        args.extend(ticket_types)
    if venues:
        clauses.append("v.venue_name IN (" + ",".join("?" for _ in venues) + ")")
        args.extend(venues)
    if horse_number is not None:
        clauses.append("EXISTS (SELECT 1 FROM rb_ticket_selections s WHERE s.ticket_id = k.id AND s.horse_number = ?)")
        args.append(int(horse_number))
    if horses_in_race is not None:
        clauses.append("t.number_of_horses = ?")
        args.append(int(horses_in_race))
    if distance is not None:
        clauses.append("t.distance = ?")
        args.append(int(distance))
    if str(horse_text or "").strip():
        clauses.append("EXISTS (SELECT 1 FROM rb_ticket_selections s JOIN horses h ON h.id = s.horse_id "
                       "WHERE s.ticket_id = k.id AND instr(RF_CASEFOLD(h.horse_name), RF_CASEFOLD(?)) > 0)")
        args.append(str(horse_text).strip())
    if odds_min is not None:
        clauses.append("k.odds >= ?")
        args.append(float(odds_min))
    if odds_max is not None:
        clauses.append("k.odds <= ?")
        args.append(float(odds_max))
    sql = (_TK_SELECT + " WHERE " + " AND ".join(clauses) +
           " ORDER BY t.race_date DESC, t.program_number DESC, k.id DESC LIMIT ?")
    return _tk_attach_picks(_rf_rows(sql, args + [int(limit)]))


def _tk_choice_input(label, names, key, placeholder):
    import inspect
    try:
        parameters = inspect.signature(st.selectbox).parameters
    except (TypeError, ValueError):
        parameters = {}
    if "accept_new_options" in parameters:
        return st.selectbox(label, names, index=None, accept_new_options=True, key=key, placeholder=placeholder) or ""
    chosen = st.selectbox(label + " — registered", [""] + list(names), key=key + "_pick",
                          format_func=lambda value: value or "(none)")
    typed = st.text_input(label + " — or type a new one", key=key + "_typed")
    return typed.strip() or chosen or ""


def _tk_adjust(count_key, change, maximum):
    st.session_state[count_key] = max(1, min(maximum, int(st.session_state.get(count_key, 1)) + change))


def _tk_odds_text(row):
    value = row.get("odds")
    return f" · Odds {float(value):g}" if value is not None else ""


def _tk_article_panel(owner_id, post, template):
    _tk_ensure_schema()
    post_id = post["id"]
    maximum = int(template["number_of_horses"]) if template and template.get("number_of_horses") else 18
    notice = st.session_state.pop(f"tk_notice_{owner_id}_{post_id}", None)
    if notice:
        st.success(notice)
    tickets = _tk_post_tickets(owner_id, post_id)
    if tickets:
        bet = sum(t["amount"] for t in tickets)
        back = sum(t["return_amount"] for t in tickets)
        st.markdown(f"**Tickets: {len(tickets)}** · Bet {_tk_money(bet)} · Return {_tk_money(back)} · Net {_tk_money(back - bet, True)}")
        for ticket in tickets:
            label, colour = _tk_result(ticket["amount"], ticket["return_amount"])
            net = ticket["return_amount"] - ticket["amount"]
            st.markdown(f"**{ticket['ticket_type']}** · {ticket['picks']}{_tk_odds_text(ticket)} · Bet {_tk_money(ticket['amount'])} · "
                        f"Return {_tk_money(ticket['return_amount'])} · Net {_tk_money(net, True)} · :{colour}[**{label}**]")
            if st.checkbox(f"Delete ticket #{ticket['id']}", key=f"tk_del_{owner_id}_{ticket['id']}"):
                if st.button("Confirm delete", key=f"tk_del_go_{owner_id}_{ticket['id']}"):
                    _tk_delete(owner_id, ticket["id"])
                    st.session_state.pop(f"tk_del_{owner_id}_{ticket['id']}", None)
                    st.rerun()
    else:
        st.caption("No tickets logged for this race yet.")
    generation = st.session_state.get(f"tk_gen_{owner_id}_{post_id}", 0)
    base = f"tk_{owner_id}_{post_id}_{generation}"
    count_key = base + "_count"
    st.session_state.setdefault(count_key, 1)
    st.markdown("**Add a ticket**")
    ticket_type = _tk_choice_input("Ticket type (e.g. 単勝, 複勝, 馬連)", _tk_ticket_type_names(owner_id), base + "_type",
                                   "Choose a registered type or type a new one")
    horse_names = _tk_horse_names(owner_id)
    selections = []
    for index in range(int(st.session_state[count_key])):
        left, right = st.columns([1, 3])
        with left:
            number = st.number_input(f"Number {index + 1}", min_value=1, max_value=maximum, value=None, step=1,
                                     key=f"{base}_number_{index}")
        with right:
            horse = _tk_choice_input(f"Horse for number {index + 1} — optional", horse_names, f"{base}_horse_{index}",
                                     "Choose a registered horse or type a new name")
        selections.append((number, horse))
    add_col, remove_col = st.columns(2)
    add_col.button("Add another number", key=base + "_add", on_click=_tk_adjust, args=(count_key, 1, maximum))
    remove_col.button("Remove last number", key=base + "_remove", on_click=_tk_adjust, args=(count_key, -1, maximum))
    amount = st.number_input("Bet amount (¥)", min_value=0, max_value=1_000_000_000, value=None, step=100, key=base + "_amount")
    odds = st.number_input("Odds — optional", min_value=1.0, max_value=100000.0, value=None, step=0.1, format="%.1f", key=base + "_odds")
    returned = st.number_input("Return received (¥) — enter 0 if the ticket lost", min_value=0, max_value=1_000_000_000,
                               value=None, step=100, key=base + "_return")
    if st.button("Save ticket", key=base + "_save"):
        try:
            _tk_save(owner_id, post_id, ticket_type, selections, amount, returned, odds=odds)
        except Exception as error:
            st.error(f"Ticket was not saved: {error}")
        else:
            st.session_state[f"tk_gen_{owner_id}_{post_id}"] = generation + 1
            st.session_state[f"tk_notice_{owner_id}_{post_id}"] = "Ticket saved."
            st.rerun()


def _tk_search_panel(owner_id):
    import pandas as pd
    with st.expander("Ticket Log Search — winning and losing bets", expanded=False):
        _tk_ensure_schema()
        left, right = st.columns(2)
        with left:
            result = st.selectbox("Result", _TK_RESULT_CHOICES, key=f"tk_s_result_{owner_id}")
            horse_number = st.number_input("Bet on horse number", min_value=1, max_value=99, value=None, step=1,
                                           key=f"tk_s_number_{owner_id}")
            distance = st.number_input("Race distance (m)", min_value=1, max_value=5000, value=None, step=100,
                                       key=f"tk_s_distance_{owner_id}")
        with right:
            horses_in_race = st.number_input("Number of horses in race", min_value=1, max_value=18, value=None, step=1,
                                             key=f"tk_s_field_{owner_id}")
            horse_text = st.text_input("Horse name contains", key=f"tk_s_horse_{owner_id}")
            ticket_types = st.multiselect("Ticket type", _tk_ticket_type_names(owner_id), key=f"tk_s_type_{owner_id}",
                                          placeholder="All ticket types")
        venue_names = [r["venue_name"] for r in _rf_rows(
            "SELECT DISTINCT v.venue_name FROM rf_race_templates t JOIN venues v ON v.id = t.venue_id AND v.owner_id = t.owner_id "
            "WHERE t.owner_id = ? ORDER BY v.venue_name", (owner_id,))]
        venues = st.multiselect("Venue", venue_names, key=f"tk_s_venue_{owner_id}", placeholder="All venues")
        odds_from_col, odds_to_col = st.columns(2)
        with odds_from_col:
            odds_min = st.number_input("Odds from", min_value=1.0, max_value=100000.0, value=None, step=0.1, format="%.1f", key=f"tk_s_odds_from_{owner_id}")
        with odds_to_col:
            odds_max = st.number_input("Odds to", min_value=1.0, max_value=100000.0, value=None, step=0.1, format="%.1f", key=f"tk_s_odds_to_{owner_id}")
        if odds_min is not None and odds_max is not None and odds_min > odds_max:
            st.error("Odds from must not be higher than Odds to.")
            return
        if odds_min is not None or odds_max is not None:
            st.caption("Tickets saved without odds are not included when an odds range is set.")
        rows = _tk_search_rows(owner_id, result, ticket_types, horse_number, horses_in_race, distance, horse_text, venues, odds_min=odds_min, odds_max=odds_max)
        if not rows:
            st.info("No tickets match these conditions.")
            return
        bet = sum(r["amount"] for r in rows)
        back = sum(r["return_amount"] for r in rows)
        hits = sum(1 for r in rows if r["return_amount"] > 0)
        st.markdown(f"**{len(rows):,} ticket(s)** · Bet {_tk_money(bet)} · Return {_tk_money(back)} · Net {_tk_money(back - bet, True)} · "
                    f"Winning tickets {hits:,} ({hits / len(rows):.0%})")
        latest = rows[0]
        try:
            from datetime import date
            ago = (date.today() - date.fromisoformat(str(latest["race_date"])[:10])).days
            ago_text = f" ({ago:,} days ago)"
        except ValueError:
            ago_text = ""
        st.markdown(f"**Most recent match:** {latest['race_date']}{ago_text} · {latest['venue_name'] or '(Venue not set)'} "
                    f"R{latest['program_number']} {latest['race_name'] or ''} · {latest['distance']}m · "
                    f"{latest['number_of_horses']} horses · {latest['ticket_type']} {latest['picks']}")
        table = pd.DataFrame([{
            "Race date": str(r["race_date"]), "Venue": r["venue_name"] or "", "R": int(r["program_number"]),
            "Race": r["race_name"] or "", "Distance (m)": int(r["distance"]), "Horses": int(r["number_of_horses"]),
            "Ticket": r["ticket_type"], "Numbers (horses)": r["picks"],
            "Odds": float(r["odds"]) if r.get("odds") is not None else None, "Bet (¥)": int(r["amount"]),
            "Return (¥)": int(r["return_amount"]), "Net (¥)": int(r["return_amount"] - r["amount"]),
            "Result": _tk_result(r["amount"], r["return_amount"])[0], "Article": r["title"],
        } for r in rows])
        st.dataframe(table, hide_index=True, use_container_width=True)
        if len(rows) >= 500:
            st.caption("Showing the 500 most recent matching tickets. Add conditions to narrow the search.")


def _rb_page(owner_id):
    st.header('Race Blog')
    st.caption('Private articles for your account. Add tags by typing a tag and pressing Enter.')
    notice = st.session_state.pop(f'rb_blog_notice_{owner_id}', None)
    if notice:
        st.success(notice)
    templates = {row['id']: row for row in _rf_templates(owner_id)}
    generation_key = f'rb_create_generation_{owner_id}'
    generation = st.session_state.get(generation_key, 0)
    prefix = f'rb_create_{owner_id}_{generation}'
    with st.expander('Write a Race Blog Article', expanded=False):
        if not templates:
            st.info('Create a race template first.')
        else:
            with st.form(prefix):
                template_id = st.selectbox('Race template for this article', list(templates), format_func=lambda value: _rf_label(templates[value]), key=prefix + '_template')
                title = st.text_input('Article title', max_chars=200, key=prefix + '_title')
                body = st.text_area('Article text — Markdown supported', height=280, max_chars=200000, key=prefix + '_body')
                tags = _rb_tag_input(owner_id, 'Tags — type a tag and press Enter', prefix + '_tags')
                bet_amount = st.number_input("Bet amount (¥) — optional", min_value=0, max_value=1000000000, value=None, step=100, key=prefix + "_bet")
                return_amount = st.number_input("Return received (¥) — total paid back, 0 if you lost", min_value=0, max_value=1000000000, value=None, step=100, key=prefix + "_return")
                st.caption("The result (Win, Lose, or Win but lost money) is calculated from these two amounts after you save.")
                uploads = st.file_uploader('Images — up to six, 5 MB each', type=['jpg', 'jpeg', 'png', 'webp'], accept_multiple_files=True, key=prefix + '_uploads')
                save = st.form_submit_button('Save Blog Article')
            if save:
                try:
                    post_id = _bt_save(_rb_save, bet_amount, return_amount, owner_id, template_id, title, body, tags, uploads)
                except Exception as error:
                    st.error(f'Article was not saved: {error}')
                else:
                    st.session_state[generation_key] = generation + 1
                    st.session_state[f'rb_blog_notice_{owner_id}'] = f'Article #{post_id} saved.'
                    st.rerun()
    _tk_search_panel(owner_id)
    _rbl_render(owner_id, templates)


def _rf_venue_migrate():
    conn = _rf_db()
    try:
        conn.execute("BEGIN IMMEDIATE")
        try:
            if "venue_id" not in {r["name"] for r in conn.execute("PRAGMA table_info(rf_race_templates)")}:
                conn.execute("ALTER TABLE rf_race_templates ADD COLUMN venue_id INTEGER REFERENCES venues(id)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_rf_template_venue ON rf_race_templates(owner_id,venue_id)")
            conn.commit()
        except Exception:
            conn.rollback()
            raise
    finally:
        conn.close()


def _rf_venue_options(owner_id):
    rows = get_user_venues(owner_id)
    return [None]+[r["id"] for r in rows], {r["id"]:r["venue_name"] for r in rows}


def _rf_template_venue_input(owner_id):
    ids, labels = _rf_venue_options(owner_id)
    if not labels:
        st.info("Register a venue from the Venues menu before saving a template.")
    return st.selectbox("Venue — required when saving a template",ids,
        format_func=lambda value:"(Select a venue)" if value is None else labels[value],
        key=f"rf_template_venue_{owner_id}")


def _rf_templates(owner_id):
    return _rf_rows("""SELECT t.*,rn.race_name,rc.race_class_name,v.venue_name
        FROM rf_race_templates t
        LEFT JOIN race_names rn ON rn.id=t.race_name_id AND rn.owner_id=t.owner_id
        LEFT JOIN race_classes rc ON rc.id=t.race_class_id AND rc.owner_id=t.owner_id
        LEFT JOIN venues v ON v.id=t.venue_id AND v.owner_id=t.owner_id
        WHERE t.owner_id=? ORDER BY t.race_date DESC,t.program_number,t.id DESC""",(owner_id,))


def _rf_label(row):
    return (f"{row['race_date']} | {row.get('venue_name') or '(Venue not set)'} | "
        f"R{row['program_number']} | {row.get('race_name') or '(Race name unavailable)'} | "
        f"{row['distance']}m | {row['number_of_horses']} horses"
        +(f" | {row['race_class_name']}" if row.get("race_class_name") else ""))


def _rf_template(owner_id,template_id):
    row=next((r for r in _rf_templates(owner_id) if r["id"]==template_id),None)
    if row is None or not row.get("race_name"):
        raise ValueError("The race template or its race name is unavailable.")
    _rf_resolve_class(owner_id,None,row["race_class_id"])
    if row.get("venue_id") is not None and not row.get("venue_name"):
        raise ValueError("The template's venue is unavailable. Choose a valid venue and save the template again.")
    return row


def _rf_save_template(owner_id,name_id,new_name,race_date,program,distance,horses,class_id,*,venue_id=None):
    if venue_id is None:
        raise ValueError("Select a venue before saving the race template.")
    if not 1<=int(program)<=12 or not 1<=int(distance)<=5000 or not 1<=int(horses)<=18:
        raise ValueError("Race template numbers are outside the supported ranges.")
    if not date(1980,1,1)<=race_date<=date(2100,12,31):
        raise ValueError("Race date must be between 1980 and 2100.")
    conn=_rf_db()
    try:
        with conn:
            if not conn.execute("SELECT 1 FROM venues WHERE owner_id=? AND id=?",(owner_id,venue_id)).fetchone():
                raise ValueError("The selected venue does not belong to this account.")
            if class_id is not None and not conn.execute("SELECT 1 FROM race_classes WHERE owner_id=? AND id=?",(owner_id,class_id)).fetchone():
                raise ValueError("The selected class does not belong to this account.")
            if name_id is None:
                name=new_name.strip()
                if not name or len(name)>200:
                    raise ValueError("Enter a race name of 1–200 characters.")
                found=conn.execute("SELECT id FROM race_names WHERE owner_id=? AND RF_CASEFOLD(race_name)=RF_CASEFOLD(?)",(owner_id,name)).fetchone()
                name_id=found["id"] if found else conn.execute("INSERT INTO race_names(owner_id,race_name) VALUES (?,?)",(owner_id,name)).lastrowid
            elif not conn.execute("SELECT 1 FROM race_names WHERE owner_id=? AND id=?",(owner_id,name_id)).fetchone():
                raise ValueError("Race name does not belong to this account.")
            conn.execute("""INSERT INTO rf_race_templates
                (owner_id,race_name_id,race_date,program_number,distance,number_of_horses,race_class_id,venue_id)
                VALUES (?,?,?,?,?,?,?,?)
                ON CONFLICT(owner_id,race_name_id,race_date,program_number) DO UPDATE SET
                distance=excluded.distance,number_of_horses=excluded.number_of_horses,
                race_class_id=excluded.race_class_id,venue_id=excluded.venue_id""",
                (owner_id,name_id,race_date.isoformat(),int(program),int(distance),int(horses),class_id,venue_id))
    finally:
        conn.close()


def _rf_load(owner_id,template_id,mode,target_keys=None):
    try:
        row=_rf_template(owner_id,template_id)
        if mode=="registration":
            values={"selected_race_idx":row["race_name"],"date_of_race":date.fromisoformat(row["race_date"]),
                "program_number":row["program_number"],"distance":row["distance"],
                "number_of_horses":row["number_of_horses"],"race_class_id":row["race_class_id"]}
            if row.get("venue_id") is not None:
                values["selected_venue_idx"]=row["venue_name"]
            if not target_keys or any(field not in target_keys for field in values):
                raise ValueError("Registration widget mapping is incomplete.")
            for field,value in values.items():
                st.session_state[target_keys[field]]=value
            for field in ("selected_race_idx","selected_venue_idx"):
                if field in values:
                    st.session_state[target_keys[field]+"_new_name"]=""
        else:
            reset_filter_values(owner_id)
            values={"race_name_id":row["race_name_id"],"race_class_id":row["race_class_id"],
                "venue_ids":[row["venue_id"]] if row.get("venue_id") is not None else [],
                "date_from":date.fromisoformat(row["race_date"]),"date_to":date.fromisoformat(row["race_date"]),
                "program_number":row["program_number"],"number_of_horses":row["number_of_horses"],
                "distance_from":row["distance"],"distance_to":row["distance"],"enable_distance_filter":True,
                "page_number":1,"active_filter_title":"Race template: "+_rf_label(row)}
            for field,value in values.items():
                st.session_state[saved_filter_key(owner_id,field)]=value
            st.session_state[filter_load_version_key(owner_id)]+=1
            st.session_state[second_filter_key(owner_id,"enabled")]=False
            st.session_state.pop(_review_filter_restore_key(owner_id),None)
            st.session_state.pop("selected_review_checklist_id",None)
        notice="Loaded: "+_rf_label(row)
        if row.get("venue_id") is None:
            notice+=". This older template has no venue. Re-save it with a venue; registration venue was not changed and Review has no venue restriction."
        st.session_state[f"rf_notice_{mode}_{owner_id}"]=notice
    except (ValueError,sqlite3.Error) as error:
        st.session_state[f"rf_error_{mode}_{owner_id}"]=str(error)


def _rf_venue_editor_key(owner_id,entry_id,field):
    return f"rf_venue_editor_{owner_id}_{entry_id}_{field}"


def _rf_venue_editor_widget(widget_function,*args,**kwargs):
    key=kwargs.get("key")
    if key is not None and key in st.session_state:
        if getattr(widget_function,"__name__","")=="selectbox":
            kwargs["index"]=None
        else:
            kwargs["value"]=None
    return widget_function(*args,**kwargs)


def _rf_venue_load_editor(owner_id, entry_id, template_id):
    try:
        if not _rf_rows('SELECT id FROM checklists WHERE owner_id=? AND id=?', (owner_id, entry_id)):
            raise ValueError('Checklist is unavailable.')
        row = _rf_template(owner_id, template_id)
        race_ids = [None] + [r['id'] for r in get_user_race_names(owner_id)]
        venue_ids = [None] + [r['id'] for r in get_user_venues(owner_id)]
        values = {'edit_race_idx': race_ids.index(row['race_name_id']), 'edit_distance': row['distance'], 'edit_date': date.fromisoformat(row['race_date']), 'edit_program_number': row['program_number'], 'edit_number_of_horses': row['number_of_horses']}
        if row.get('venue_id') is not None:
            values['edit_venue_idx'] = venue_ids.index(row['venue_id'])
        for field, value in values.items():
            st.session_state[_rf_venue_editor_key(owner_id, entry_id, field)] = value
        st.session_state[f'rf_editor_class_{owner_id}_{entry_id}'] = row['race_class_id']
        _cru_clear_for_template(owner_id, entry_id, values)
        message = 'Loaded into editor: ' + _rf_label(row) + '. Click Update Checklist to save.'
        if row.get('venue_id') is None:
            message += ' The existing venue was left unchanged.'
        st.session_state[f'rf_venue_editor_notice_{owner_id}_{entry_id}'] = message
    except (ValueError, sqlite3.Error) as error:
        st.session_state[f'rf_venue_editor_error_{owner_id}_{entry_id}'] = str(error)



def _rf_venue_editor_loader(owner_id,entry):
    entry_id=entry["id"]
    notice=st.session_state.pop(f"rf_venue_editor_notice_{owner_id}_{entry_id}",None)
    error=st.session_state.pop(f"rf_venue_editor_error_{owner_id}_{entry_id}",None)
    if notice:
        st.success(notice)
    if error:
        st.error(error)
    with st.expander("Load Race Template into This Checklist",expanded=False):
        rows=_rf_templates(owner_id)
        if not rows:
            st.info("Create a race template first.")
            return
        lookup={r["id"]:r for r in rows}
        selected=st.selectbox("Race template for this checklist",[None]+list(lookup),
            format_func=lambda value:"(Select a template)" if value is None else _rf_label(lookup[value]),
            key=f"rf_venue_editor_template_{owner_id}_{entry_id}")
        st.caption("Loads race name, venue, date, program number, distance, number of horses, and class. It does not change Review filters or save the record until you click Update Checklist.")
        st.button("Load into Checklist Editor",key=f"rf_venue_editor_load_{owner_id}_{entry_id}",
            disabled=selected is None,on_click=_rf_venue_load_editor,args=(owner_id,entry_id,selected))


def _rf_venue_set_existing(owner_id,template_id,venue_id):
    if venue_id is None:
        raise ValueError("Select a venue.")
    conn=_rf_db()
    try:
        with conn:
            if not conn.execute("SELECT 1 FROM venues WHERE owner_id=? AND id=?",(owner_id,venue_id)).fetchone():
                raise ValueError("The selected venue does not belong to this account.")
            cursor=conn.execute("UPDATE rf_race_templates SET venue_id=? WHERE owner_id=? AND id=?",(venue_id,owner_id,template_id))
            if cursor.rowcount!=1:
                raise ValueError("Race template is unavailable.")
    finally:
        conn.close()


def _rf_venue_existing_editor(owner_id):
    with st.expander("Set Venue on an Existing Template",expanded=False):
        rows=_rf_templates(owner_id)
        ids,labels=_rf_venue_options(owner_id)
        if not rows or len(ids)==1:
            st.info("Register a race template and at least one venue first.")
            return
        lookup={r["id"]:r for r in rows}
        selected=st.selectbox("Existing race template",list(lookup),
            format_func=lambda value:_rf_label(lookup[value]),key=f"rf_venue_existing_{owner_id}")
        row=lookup[selected]
        current=row.get("venue_id") if row.get("venue_id") in ids else None
        key=f"rf_venue_existing_choice_{owner_id}_{selected}"
        venue=st.selectbox("Venue for this template",ids,
            index=None if key in st.session_state else ids.index(current),
            format_func=lambda value:"(Select a venue)" if value is None else labels[value],key=key)
        st.caption("Updates only this template's venue. Its ID, other settings, blog links, and existing checklists are unchanged.")
        if st.button("Save Template Venue",key=f"rf_venue_existing_save_{owner_id}",disabled=venue is None):
            try:
                _rf_venue_set_existing(owner_id,selected,venue)
                st.success("Template venue saved. Other template settings were preserved.")
            except (ValueError,sqlite3.Error) as error:
                st.error(str(error))

def _rf_db():
    conn = get_db_connection()
    conn.execute("PRAGMA foreign_keys = ON")
    conn.create_function("RF_CASEFOLD", 1, lambda x: str(x or "").casefold())
    return conn


def _rf_rows(sql, args=()):
    conn = _rf_db()
    try:
        return [dict(row) for row in conn.execute(sql, args).fetchall()]
    finally:
        conn.close()


def _rf_migrate():
    conn = _rf_db()
    try:
        exists = conn.execute("SELECT 1 FROM sqlite_master WHERE name='rf_versions' AND type='table'").fetchone()
        if exists and conn.execute("SELECT 1 FROM rf_versions WHERE version='20261114-v2'").fetchone():
            return
        conn.execute("BEGIN IMMEDIATE")
        try:
            conn.execute("CREATE TABLE IF NOT EXISTS race_classes (id INTEGER PRIMARY KEY AUTOINCREMENT, owner_id INTEGER NOT NULL REFERENCES users(id), race_class_name TEXT NOT NULL, UNIQUE(owner_id,race_class_name))")
            if "race_class_id" not in {r["name"] for r in conn.execute("PRAGMA table_info(checklists)")}:
                conn.execute("ALTER TABLE checklists ADD COLUMN race_class_id INTEGER REFERENCES race_classes(id)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_rf_checklist_class ON checklists(owner_id,race_class_id)")
            conn.execute("""CREATE TABLE IF NOT EXISTS rf_race_templates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                owner_id INTEGER NOT NULL REFERENCES users(id),
                race_name_id INTEGER NOT NULL REFERENCES race_names(id),
                race_date TEXT NOT NULL,
                program_number INTEGER NOT NULL CHECK(program_number BETWEEN 1 AND 12),
                distance INTEGER NOT NULL CHECK(distance BETWEEN 1 AND 5000),
                number_of_horses INTEGER NOT NULL CHECK(number_of_horses BETWEEN 1 AND 18),
                race_class_id INTEGER REFERENCES race_classes(id),
                UNIQUE(owner_id,race_name_id,race_date,program_number))""")
            conn.execute("""CREATE TABLE IF NOT EXISTS rf_blog_posts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                owner_id INTEGER NOT NULL REFERENCES users(id),
                template_id INTEGER NOT NULL REFERENCES rf_race_templates(id),
                title TEXT NOT NULL, body TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)""")
            conn.execute("""CREATE TABLE IF NOT EXISTS rf_blog_tags (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                owner_id INTEGER NOT NULL REFERENCES users(id),
                name TEXT NOT NULL, normalized TEXT NOT NULL,
                UNIQUE(owner_id,normalized))""")
            conn.execute("""CREATE TABLE IF NOT EXISTS rf_blog_post_tags (
                post_id INTEGER NOT NULL REFERENCES rf_blog_posts(id) ON DELETE CASCADE,
                tag_id INTEGER NOT NULL REFERENCES rf_blog_tags(id),
                PRIMARY KEY(post_id,tag_id))""")
            conn.execute("""CREATE TABLE IF NOT EXISTS rf_blog_images (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                owner_id INTEGER NOT NULL REFERENCES users(id),
                post_id INTEGER NOT NULL REFERENCES rf_blog_posts(id) ON DELETE CASCADE,
                filename TEXT NOT NULL, mime_type TEXT NOT NULL, image_data BLOB NOT NULL)""")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_rf_posts_owner ON rf_blog_posts(owner_id,id DESC)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_rf_images_post ON rf_blog_images(owner_id,post_id)")
            conn.execute("CREATE TABLE IF NOT EXISTS rf_versions(version TEXT PRIMARY KEY)")
            conn.execute("INSERT INTO rf_versions(version) VALUES ('20261114-v2')")
            conn.commit()
        except Exception:
            conn.rollback()
            raise
    finally:
        conn.close()


def _rf_class_options(owner_id):
    rows = _rf_rows("SELECT id,race_class_name FROM race_classes WHERE owner_id=? ORDER BY race_class_name COLLATE NOCASE,id", (owner_id,))
    return [None] + [r["id"] for r in rows], ["(No selection)"] + [r["race_class_name"] for r in rows]


def _rf_class_select(owner_id, key, current=None):
    ids, labels = _rf_class_options(owner_id)
    current = current if current in ids else None
    return st.selectbox("Race Class", ids,
        index=None if key in st.session_state else ids.index(current),
        format_func=lambda value: labels[ids.index(value)], key=key)


def _rf_resolve_class(owner_id, checklist_id, value):
    if value is _RF_UNSET:
        if checklist_id is None:
            return None
        rows = _rf_rows("SELECT race_class_id FROM checklists WHERE owner_id=? AND id=?", (owner_id,checklist_id))
        return rows[0]["race_class_id"] if rows else None
    if value is not None and not _rf_rows("SELECT id FROM race_classes WHERE owner_id=? AND id=?", (owner_id,value)):
        raise ValueError("The selected race class does not belong to this account.")
    return value


def _rf_enrich(function):
    import functools
    @functools.wraps(function)
    def wrapped(owner_id, *args, **kwargs):
        records = function(owner_id, *args, **kwargs)
        rows = _rf_rows("""SELECT c.id,c.race_class_id,rc.race_class_name FROM checklists c
            LEFT JOIN race_classes rc ON rc.id=c.race_class_id AND rc.owner_id=c.owner_id
            WHERE c.owner_id=?""", (owner_id,))
        extra = {r["id"]:r for r in rows}
        for entry in records:
            value = extra.get(entry["id"], {})
            entry["race_class_id"] = value.get("race_class_id")
            entry["race_class_name"] = value.get("race_class_name") or ""
        return records
    return wrapped


def _rf_classes_page(owner_id):
    st.header("Race Classes")
    with st.form(f"rf_add_class_{owner_id}", clear_on_submit=True):
        name = st.text_input("New race class", max_chars=100)
        submitted = st.form_submit_button("Register Race Class")
    if submitted:
        if not name.strip():
            st.error("Enter a race-class name.")
        else:
            conn = _rf_db()
            try:
                with conn:
                    conn.execute("INSERT INTO race_classes(owner_id,race_class_name) VALUES (?,?)", (owner_id,name.strip()))
                st.rerun()
            except sqlite3.IntegrityError:
                st.error("This race class is already registered.")
            finally:
                conn.close()
    rows = _rf_rows("SELECT id,race_class_name FROM race_classes WHERE owner_id=? ORDER BY race_class_name", (owner_id,))
    for row in rows:
        with st.expander(row["race_class_name"]):
            with st.form(f"rf_rename_class_{owner_id}_{row['id']}"):
                name = st.text_input("Race-class name", value=row["race_class_name"], max_chars=100)
                rename = st.form_submit_button("Rename Race Class")
            if rename:
                if not name.strip():
                    st.error("Enter a race-class name.")
                    continue
                conn = _rf_db()
                try:
                    with conn:
                        conn.execute("UPDATE race_classes SET race_class_name=? WHERE owner_id=? AND id=?", (name.strip(),owner_id,row["id"]))
                    st.rerun()
                except sqlite3.IntegrityError:
                    st.error("This race class already exists.")
                finally:
                    conn.close()
    st.caption("Renaming preserves associations. Class deletion is not enabled.")










def _rf_templates_page(owner_id):
    _rtn_require_native()
    st.header('Race Templates')
    names = {r['id']: r['race_name'] for r in get_user_race_names(owner_id)}
    st.caption('Saving the same race name, date, and program number updates that template. Existing checklist records do not change.')
    with st.form(f'rf_template_form_{owner_id}'):
        name_id, name = _rtn_input(owner_id, f'rtn_create_{owner_id}')
        race_date = st.date_input('Race date', value=date.today(), min_value=date(1980, 1, 1), max_value=date(2100, 12, 31))
        program = st.number_input('Program number', min_value=1, max_value=12, value=1)
        distance = st.number_input('Distance (meters)', min_value=1, max_value=5000, value=1600, step=100)
        horses = st.number_input('Number of horses', min_value=1, max_value=18, value=18)
        class_id = _rf_class_select(owner_id, f'rf_template_class_{owner_id}')
        rf_template_venue_id = _rf_template_venue_input(owner_id)
        submitted = st.form_submit_button('Save Race Template')
    if submitted:
        try:
            _rf_save_template(owner_id, name_id, name, race_date, program, distance, horses, class_id, venue_id=rf_template_venue_id)
            st.success('Race template saved.')
        except (ValueError, sqlite3.Error) as error:
            st.error(f'Could not save template: {error}')
    rows = _rf_templates(owner_id)
    if rows:
        st.dataframe(pd.DataFrame([{'ID': r['id'], 'Date': r['race_date'], 'Race': r['race_name'] or '', 'Program': r['program_number'], 'Distance': r['distance'], 'Horses': r['number_of_horses'], 'Class': r['race_class_name'] or '', 'Venue': r.get('venue_name') or '(Not set)'} for r in rows]), hide_index=True, width='stretch')
    else:
        st.info('No race templates registered yet.')
    _rf_venue_existing_editor(owner_id)
    _rt_manage(owner_id)





def _rf_seeded_widget(widget_function, *args, **kwargs):
    key = kwargs.get("key")
    if key is not None and key in st.session_state:
        kwargs["value"] = None
    return widget_function(*args, **kwargs)




def _rf_loader(owner_id, mode, target_keys=None):
    notice = st.session_state.pop(f"rf_notice_{mode}_{owner_id}",None)
    error = st.session_state.pop(f"rf_error_{mode}_{owner_id}",None)
    if notice:
        st.success(notice)
    if error:
        st.error(error)
    with st.expander("Load Race Template", expanded=False):
        rows = _rf_templates(owner_id)
        if not rows:
            st.info("Create a race template from the Race Templates menu.")
            return
        lookup = {r["id"]:r for r in rows}
        selected = st.selectbox("Race template", [None]+list(lookup), format_func=lambda x: "(Select a template)" if x is None else _rf_label(lookup[x]), key=f"rf_loader_{mode}_{owner_id}")
        st.caption("Load replaces first-filter conditions with this race's settings and disables the second filter." if mode=="review" else "Load fills race fields. It does not save a checklist.")
        st.button("Load Race Template", key=f"rf_load_button_{mode}_{owner_id}", disabled=selected is None, on_click=_rf_load, args=(owner_id,selected,mode,target_keys))


def _rf_tags(text):
    tags = {}
    for part in text.split(","):
        value = part.strip()
        if not value:
            continue
        if len(value)>60:
            raise ValueError("Each tag must be 60 characters or fewer.")
        tags.setdefault(value.casefold(),value)
    if len(tags)>20:
        raise ValueError("Use no more than 20 tags.")
    return tags


def _rf_images(uploads):
    import io
    import warnings
    from pathlib import Path
    from PIL import Image, ImageOps
    if len(uploads)>6:
        raise ValueError("Upload no more than six images.")
    prepared, total = [], 0
    for upload in uploads:
        raw = upload.getvalue()
        if not raw or len(raw)>5*1024*1024:
            raise ValueError("Each image must be nonempty and no larger than 5 MB.")
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(raw)) as image:
                if image.format not in {"JPEG","PNG","WEBP"} or image.width*image.height>20_000_000:
                    raise ValueError("Use JPEG/PNG/WebP images no larger than 20 megapixels.")
                image.verify()
            with Image.open(io.BytesIO(raw)) as original:
                image = ImageOps.exif_transpose(original)
                image.load()
                alpha = image.mode in {"RGBA","LA"} or "transparency" in image.info
                # A fresh image avoids retaining uploaded metadata.
                pixels = image.convert("RGBA" if alpha else "RGB")
                clean = Image.new(pixels.mode,pixels.size)
                clean.paste(pixels)
                output = io.BytesIO()
                clean.save(output,format="PNG" if alpha else "JPEG",**({} if alpha else {"quality":90}))
        data = output.getvalue()
        total += len(data)
        if total>20*1024*1024:
            raise ValueError("Combined processed images must not exceed 20 MB.")
        name = Path(upload.name.replace("\\","/").split("/")[-1]).stem[:160] or "image"
        prepared.append((name+(".png" if alpha else ".jpg"), "image/png" if alpha else "image/jpeg",data))
    return prepared


def _rf_save_post(owner_id,template_id,title,body,tag_text,uploads):
    title, body = title.strip(), body.strip()
    if not title or not body or len(title)>200 or len(body)>200_000:
        raise ValueError("Enter a title (1–200 characters) and article text (1–200,000 characters).")
    tags, images = _rf_tags(tag_text), _rf_images(uploads)
    _rf_template(owner_id,template_id)
    conn = _rf_db()
    try:
        with conn:
            if not conn.execute("SELECT 1 FROM rf_race_templates WHERE owner_id=? AND id=?", (owner_id,template_id)).fetchone():
                raise ValueError("Race template is unavailable.")
            post_id = conn.execute("INSERT INTO rf_blog_posts(owner_id,template_id,title,body) VALUES (?,?,?,?)", (owner_id,template_id,title,body)).lastrowid
            for normalized,name in tags.items():
                conn.execute("INSERT INTO rf_blog_tags(owner_id,name,normalized) VALUES (?,?,?) ON CONFLICT(owner_id,normalized) DO NOTHING", (owner_id,name,normalized))
                tag_id = conn.execute("SELECT id FROM rf_blog_tags WHERE owner_id=? AND normalized=?", (owner_id,normalized)).fetchone()["id"]
                conn.execute("INSERT INTO rf_blog_post_tags(post_id,tag_id) VALUES (?,?)", (post_id,tag_id))
            for name,mime,data in images:
                conn.execute("INSERT INTO rf_blog_images(owner_id,post_id,filename,mime_type,image_data) VALUES (?,?,?,?,?)", (owner_id,post_id,name,mime,sqlite3.Binary(data)))
        return post_id
    finally:
        conn.close()


def _rf_search(owner_id,query,tag_text,page=1):
    tags = _rf_tags(tag_text)
    clauses, args = ["p.owner_id=?"], [owner_id]
    if query.strip():
        clauses.append("""(instr(RF_CASEFOLD(p.title||' '||p.body),RF_CASEFOLD(?))>0 OR EXISTS (
            SELECT 1 FROM rf_blog_post_tags pt JOIN rf_blog_tags tg ON tg.id=pt.tag_id
            WHERE pt.post_id=p.id AND tg.owner_id=p.owner_id AND instr(tg.normalized,RF_CASEFOLD(?))>0))""")
        args.extend([query.strip(),query.strip()])
    for tag in tags:
        clauses.append("""EXISTS (SELECT 1 FROM rf_blog_post_tags pt JOIN rf_blog_tags tg ON tg.id=pt.tag_id
            WHERE pt.post_id=p.id AND tg.owner_id=p.owner_id AND tg.normalized=?)""")
        args.append(tag)
    where = " AND ".join(clauses)
    count = _rf_rows("SELECT COUNT(*) n FROM rf_blog_posts p WHERE "+where,args)[0]["n"]
    rows = _rf_rows("SELECT p.id,p.title,p.created_at FROM rf_blog_posts p WHERE "+where+" ORDER BY p.id DESC LIMIT 20 OFFSET ?", args+[max(0,page-1)*20])
    return count,rows


def _rf_blog_page(owner_id):
    _rb_page(owner_id)


def _review_page_size_without_duplicate_default(
    widget_function,
    *args,
    **kwargs,
):
    key = kwargs.get("key")

    if key is not None and key in st.session_state:
        # index=None supplies no competing default. Streamlit uses the
        # existing Session State value associated with this widget key.
        if len(args) >= 3:
            positional = list(args)
            positional[2] = None
            args = tuple(positional)
            kwargs.pop("index", None)
        else:
            kwargs["index"] = None

    return widget_function(*args, **kwargs)

def get_db_connection():
    os.makedirs("data", exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA busy_timeout = 30000")
    conn.execute("PRAGMA journal_mode = WAL")
    return conn


def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('\n        CREATE TABLE IF NOT EXISTS users (\n            id INTEGER PRIMARY KEY AUTOINCREMENT,\n            username TEXT UNIQUE NOT NULL,\n            display_name TEXT NOT NULL,\n            password TEXT NOT NULL\n        )\n    ')
    cursor.execute('\n        CREATE TABLE IF NOT EXISTS invitation_codes (\n            code TEXT PRIMARY KEY,\n            used INTEGER DEFAULT 0\n        )\n    ')
    cursor.execute('\n        CREATE TABLE IF NOT EXISTS horses (\n            id INTEGER PRIMARY KEY AUTOINCREMENT,\n            owner_id INTEGER NOT NULL,\n            horse_name TEXT NOT NULL,\n            UNIQUE(owner_id, horse_name),\n            FOREIGN KEY(owner_id) REFERENCES users(id)\n        )\n    ')
    cursor.execute('\n        CREATE TABLE IF NOT EXISTS horse_owners (\n            id INTEGER PRIMARY KEY AUTOINCREMENT,\n            owner_id INTEGER NOT NULL,\n            horse_owner_name TEXT NOT NULL,\n            UNIQUE(owner_id, horse_owner_name),\n            FOREIGN KEY(owner_id) REFERENCES users(id)\n        )\n    ')
    cursor.execute('\n        CREATE TABLE IF NOT EXISTS jockeys (\n            id INTEGER PRIMARY KEY AUTOINCREMENT,\n            owner_id INTEGER NOT NULL,\n            jockey_name TEXT NOT NULL,\n            UNIQUE(owner_id, jockey_name),\n            FOREIGN KEY(owner_id) REFERENCES users(id)\n        )\n    ')
    cursor.execute('\n        CREATE TABLE IF NOT EXISTS trainers (\n            id INTEGER PRIMARY KEY AUTOINCREMENT,\n            owner_id INTEGER NOT NULL,\n            trainer_name TEXT NOT NULL,\n            UNIQUE(owner_id, trainer_name),\n            FOREIGN KEY(owner_id) REFERENCES users(id)\n        )\n    ')
    cursor.execute('\n        CREATE TABLE IF NOT EXISTS breeding_farms (\n            id INTEGER PRIMARY KEY AUTOINCREMENT,\n            owner_id INTEGER NOT NULL,\n            breeding_farm_name TEXT NOT NULL,\n            UNIQUE(owner_id, breeding_farm_name),\n            FOREIGN KEY(owner_id) REFERENCES users(id)\n        )\n    ')
    cursor.execute('\n        CREATE TABLE IF NOT EXISTS stallions (\n            id INTEGER PRIMARY KEY AUTOINCREMENT,\n            owner_id INTEGER NOT NULL,\n            stallion_name TEXT NOT NULL,\n            UNIQUE(owner_id, stallion_name),\n            FOREIGN KEY(owner_id) REFERENCES users(id)\n        )\n    ')
    cursor.execute('\n        CREATE TABLE IF NOT EXISTS criteria (\n            id INTEGER PRIMARY KEY AUTOINCREMENT,\n            owner_id INTEGER NOT NULL,\n            criteria_name TEXT NOT NULL,\n            UNIQUE(owner_id, criteria_name),\n            FOREIGN KEY(owner_id) REFERENCES users(id)\n        )\n    ')
    cursor.execute('\n        CREATE TABLE IF NOT EXISTS venues (\n            id INTEGER PRIMARY KEY AUTOINCREMENT,\n            owner_id INTEGER NOT NULL,\n            venue_name TEXT NOT NULL,\n            UNIQUE(owner_id, venue_name),\n            FOREIGN KEY(owner_id) REFERENCES users(id)\n        )\n    ')
    cursor.execute('\n        CREATE TABLE IF NOT EXISTS race_names (\n            id INTEGER PRIMARY KEY AUTOINCREMENT,\n            owner_id INTEGER NOT NULL,\n            race_name TEXT NOT NULL,\n            UNIQUE(owner_id, race_name),\n            FOREIGN KEY(owner_id) REFERENCES users(id)\n        )\n    ')
    cursor.execute('\n        CREATE TABLE IF NOT EXISTS checklists (\n            id INTEGER PRIMARY KEY AUTOINCREMENT,\n            owner_id INTEGER NOT NULL,\n            horse_id INTEGER,\n            horse_owner_id INTEGER,\n            jockey_id INTEGER,\n            previous_jockey_id INTEGER,\n            trainer_id INTEGER,\n            breeding_farm_id INTEGER,\n            stallion_id INTEGER,\n            broodmare_sire_id INTEGER,\n            venue_id INTEGER,\n            previous_venue_id INTEGER,\n            race_name_id INTEGER,\n            distance INTEGER,\n            previous_distance INTEGER,\n            previous_race_date TEXT,\n            interval_days INTEGER,\n            weight_change REAL,\n            date_of_race TEXT,\n            memo TEXT,\n            finished_place TEXT,\n            checklist TEXT,\n            program_number INTEGER,\n            number_of_horses INTEGER,\n            odds REAL,\n            prize REAL,\n            bracket_number INTEGER,\n            horse_number INTEGER,\n            horse_weight REAL,\n            FOREIGN KEY(owner_id) REFERENCES users(id),\n            FOREIGN KEY(horse_id) REFERENCES horses(id),\n            FOREIGN KEY(horse_owner_id) REFERENCES horse_owners(id),\n            FOREIGN KEY(jockey_id) REFERENCES jockeys(id),\n            FOREIGN KEY(previous_jockey_id) REFERENCES jockeys(id),\n            FOREIGN KEY(trainer_id) REFERENCES trainers(id),\n            FOREIGN KEY(breeding_farm_id) REFERENCES breeding_farms(id),\n            FOREIGN KEY(stallion_id) REFERENCES stallions(id),\n            FOREIGN KEY(broodmare_sire_id) REFERENCES stallions(id),\n            FOREIGN KEY(venue_id) REFERENCES venues(id),\n            FOREIGN KEY(previous_venue_id) REFERENCES venues(id),\n            FOREIGN KEY(race_name_id) REFERENCES race_names(id)\n        )\n    ')
    cursor.execute('\n        CREATE TABLE IF NOT EXISTS saved_filters (\n            id INTEGER PRIMARY KEY AUTOINCREMENT,\n            owner_id INTEGER NOT NULL,\n            title TEXT NOT NULL,\n            filter_data TEXT NOT NULL,\n            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,\n            UNIQUE(owner_id, title),\n            FOREIGN KEY(owner_id) REFERENCES users(id)\n        )\n    ')
    cursor.execute('PRAGMA table_info(checklists)')
    existing_columns = {row['name'] for row in cursor.fetchall()}
    required_columns = {'horse_owner_id': 'INTEGER', 'jockey_id': 'INTEGER', 'previous_jockey_id': 'INTEGER', 'trainer_id': 'INTEGER', 'breeding_farm_id': 'INTEGER', 'stallion_id': 'INTEGER', 'broodmare_sire_id': 'INTEGER', 'venue_id': 'INTEGER', 'previous_venue_id': 'INTEGER', 'race_name_id': 'INTEGER', 'distance': 'INTEGER', 'previous_distance': 'INTEGER', 'previous_race_date': 'TEXT', 'interval_days': 'INTEGER', 'weight_change': 'REAL', 'date_of_race': 'TEXT', 'memo': 'TEXT', 'finished_place': 'TEXT', 'checklist': 'TEXT', 'program_number': 'INTEGER', 'number_of_horses': 'INTEGER', 'odds': 'REAL', 'prize': 'REAL', 'bracket_number': 'INTEGER', 'horse_number': 'INTEGER', 'horse_weight': 'REAL', 'previous_horse_weight': 'REAL'}
    for column_name, column_type in required_columns.items():
        if column_name not in existing_columns:
            cursor.execute(f'ALTER TABLE checklists ADD COLUMN {column_name} {column_type}')
    cursor.execute('\n        CREATE UNIQUE INDEX IF NOT EXISTS unique_owner_horse_date\n        ON checklists (owner_id, horse_id, date_of_race)\n    ')
    cursor.execute('\n        CREATE INDEX IF NOT EXISTS idx_checklists_owner_date\n        ON checklists (owner_id, date_of_race DESC)\n    ')
    cursor.execute('\n        CREATE INDEX IF NOT EXISTS idx_checklists_owner_interval\n        ON checklists (owner_id, interval_days)\n    ')
    cursor.execute('\n        CREATE INDEX IF NOT EXISTS idx_checklists_owner_previous_venue\n        ON checklists (owner_id, previous_venue_id)\n    ')
    cursor.execute('\n        CREATE INDEX IF NOT EXISTS idx_checklists_owner_weight_change\n        ON checklists (owner_id, weight_change)\n    ')
    cursor.execute('\n        CREATE INDEX IF NOT EXISTS idx_saved_filters_owner\n        ON saved_filters (owner_id, created_at DESC)\n    ')
    conn.commit()
    conn.close()
    _rf_migrate()
    _rf_venue_migrate()
    _rb_migrate()





# -------------------------------------------------
# Helpers
# -------------------------------------------------
def clean_text(value):
    if value is None:
        return ""

    if isinstance(value, float) and pd.isna(value):
        return ""

    return str(value).strip()


def safe_json_loads(value):
    if not value:
        return {}

    try:
        parsed = json.loads(value)
        return parsed if isinstance(parsed, dict) else {}
    except (json.JSONDecodeError, TypeError):
        return {}


def parse_race_date(value):
    if value is None or value == "":
        return None

    if isinstance(value, pd.Timestamp):
        return value.date()

    if isinstance(value, datetime):
        return value.date()

    if isinstance(value, date):
        return value

    date_text = clean_text(value)

    if not date_text:
        return None

    try:
        return datetime.fromisoformat(date_text).date()
    except (ValueError, TypeError):
        pass

    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%Y%m%d"):
        try:
            return datetime.strptime(date_text, fmt).date()
        except (ValueError, TypeError):
            continue

    return None


def normalize_date(date_val):
    parsed_date = parse_race_date(date_val)

    if parsed_date is not None:
        return parsed_date.isoformat()

    return None


def calculate_interval_days(date_of_race, previous_race_date):
    current_date = parse_race_date(date_of_race)
    previous_date = parse_race_date(previous_race_date)

    if current_date is None or previous_date is None:
        return None

    interval_days = (current_date - previous_date).days

    return interval_days if interval_days >= 0 else None


def to_optional_int(value):
    try:
        if value is None or pd.isna(value):
            return None

        value = int(float(value))
        return value if value > 0 else None
    except (ValueError, TypeError):
        return None


def to_optional_float(value):
    try:
        if value is None or pd.isna(value):
            return None

        value = float(value)
        return value if value > 0 else None
    except (ValueError, TypeError):
        return None


def to_optional_signed_float(value):
    try:
        if value is None or pd.isna(value):
            return None

        return float(value)
    except (ValueError, TypeError):
        return None


def parse_optional_int(value):
    value = clean_text(value)

    if not value:
        return None

    try:
        return int(float(value))
    except (ValueError, TypeError):
        return None


def parse_optional_float(value):
    value = clean_text(value)

    if not value:
        return None

    try:
        return float(value)
    except (ValueError, TypeError):
        return None


def parse_boolean(value):
    if isinstance(value, bool):
        return value

    if value is None or pd.isna(value):
        return False

    normalized = clean_text(value).lower()

    return normalized in {
        "1",
        "true",
        "t",
        "yes",
        "y",
        "on",
        "checked",
        "✓",
    }


def format_signed_number(value, decimal_places=1):
    if value is None:
        return ""

    value = float(value)

    if value.is_integer():
        return str(int(value))

    return f"{value:.{decimal_places}f}".rstrip("0").rstrip(".")


def make_options(items, label_key):
    labels = ["(No selection)"] + [item[label_key] for item in items]
    ids = [None] + [item["id"] for item in items]
    return labels, ids


def get_selected_id(options_ids, selected_index):
    if selected_index < 0 or selected_index >= len(options_ids):
        return None
    return options_ids[selected_index]


def format_yen(value):
    if value is None:
        return "N/A"

    return f"¥{value:,.0f}"


# CHECKLIST_PAGING_NONE_FIX_V2

def _hcfp_int(value, default=1):
    import math

    try:
        if isinstance(value, bool):
            return int(default)

        number = float(value)

        return (
            int(number)
            if math.isfinite(number)
            else int(default)
        )

    except (TypeError, ValueError, OverflowError):
        return int(default)


def _hcfp_page(value, total_pages, fallback=1):
    maximum = max(
        1,
        _hcfp_int(total_pages, 1),
    )

    return min(
        maximum,
        max(
            1,
            _hcfp_int(
                value,
                _hcfp_int(fallback, 1),
            ),
        ),
    )


def _hcfp_prepare_state(owner_id, total_pages):
    logical_key = saved_filter_key(
        owner_id,
        "page_number",
    )

    input_key = saved_filter_key(
        owner_id,
        "page_number_input",
    )

    logical = _hcfp_page(
        st.session_state.get(logical_key),
        total_pages,
    )

    # This is the backing pagination value, not the widget key.
    st.session_state[logical_key] = logical

    # Only normalize an existing widget value before it is rendered.
    if input_key in st.session_state:
        current = st.session_state[input_key]

        normalized = _hcfp_page(
            current,
            total_pages,
            logical,
        )

        if (
            type(current) is not int
            or current != normalized
        ):
            st.session_state[input_key] = normalized


def _hcfp_resolve_page(value, owner_id, total_pages):
    logical = st.session_state.get(
        saved_filter_key(
            owner_id,
            "page_number",
        ),
        1,
    )

    widget = st.session_state.get(
        saved_filter_key(
            owner_id,
            "page_number_input",
        )
    )

    fallback = _hcfp_page(
        widget,
        total_pages,
        logical,
    )

    return _hcfp_page(
        value,
        total_pages,
        fallback,
    )


def _hcfp_number_input(*args, **kwargs):
    import inspect

    bound = inspect.signature(
        st.number_input
    ).bind_partial(*args, **kwargs)

    key = bound.arguments.get("key")
    minimum = bound.arguments.get("min_value")
    maximum = bound.arguments.get("max_value")

    default = bound.arguments.get(
        "value",
        minimum,
    )

    fallback = _hcfp_int(
        default,
        _hcfp_int(minimum, 1),
    )

    candidate = (
        st.session_state.get(key, fallback)
        if key is not None
        else fallback
    )

    candidate = _hcfp_int(
        candidate,
        fallback,
    )

    if minimum is not None:
        candidate = max(
            int(minimum),
            candidate,
        )

    if maximum is not None:
        candidate = min(
            int(maximum),
            candidate,
        )

    if key is not None and key in st.session_state:
        current = st.session_state[key]

        if (
            type(current) is not int
            or current != candidate
        ):
            st.session_state[key] = candidate

        # Session State provides the current value.
        # Avoid declaring a competing widget default.
        bound.arguments["value"] = None

    result = st.number_input(
        *bound.args,
        **bound.kwargs,
    )

    # An empty widget must never propagate None to pagination.
    # Do not modify the widget's Session State after rendering.
    result = _hcfp_int(
        result,
        candidate,
    )

    if minimum is not None:
        result = max(
            int(minimum),
            result,
        )

    if maximum is not None:
        result = min(
            int(maximum),
            result,
        )

    return result


def get_paginated_items(items, page_number, page_size):
    if (
        isinstance(page_size, str)
        and page_size.strip().casefold() == "show all"
    ):
        return items

    size = _hcfp_int(
        page_size,
        50,
    )

    # Preserve the existing nonpositive-size "show all" behavior.
    if size <= 0:
        return items

    total_pages = max(
        1,
        (len(items) + size - 1) // size,
    )

    page = _hcfp_page(
        page_number,
        total_pages,
    )

    start_index = (page - 1) * size

    return items[
        start_index:start_index + size
    ]



# -------------------------------------------------
# Saved Filter / First and Second Filter Helpers
# -------------------------------------------------
def saved_filter_key(owner_id, key_name):
    return f"saved_filter_{owner_id}_{key_name}"


def filter_selectbox_key(owner_id, field_name):
    return saved_filter_key(owner_id, f"select_{field_name}")


def filter_load_version_key(owner_id):
    return saved_filter_key(owner_id, "load_version")


def filter_widget_load_version_key(owner_id, field_name):
    return saved_filter_key(owner_id, f"widget_version_{field_name}")


def second_filter_key(owner_id, key_name):
    return f"second_filter_{owner_id}_{key_name}"


def second_filter_selectbox_key(owner_id, field_name):
    return second_filter_key(owner_id, f"select_{field_name}")


def second_filter_load_version_key(owner_id):
    return second_filter_key(owner_id, "load_version")


def second_filter_widget_load_version_key(owner_id, field_name):
    return second_filter_key(owner_id, f"widget_version_{field_name}")


# OPTIONAL_DISTANCE_AND_INTERVAL_FILTERS_V1
def get_filter_defaults():
    return {'horse_id': None, 'horse_owner_id': None, 'jockey_id': None, 'previous_jockey_id': None, 'trainer_id': None, 'breeding_farm_id': None, 'stallion_id': None, 'broodmare_sire_id': None, 'venue_ids': [], 'previous_venue_id': None, 'race_name_id': None, 'memo_keyword': '', 'program_number': 0, 'number_of_horses': 0, 'odds_from': 0.0, 'odds_to': 999.9, 'prize_from': 0.0, 'prize_to': 2000000000.0, 'criteria': [], 'criteria_mode': 'AND', 'distance_from': 0, 'distance_to': 5000, 'previous_distance_from': 0, 'previous_distance_to': 5000, 'interval_days_from': 0, 'interval_days_to': 9999, 'enable_weight_change_filter': False, 'weight_change_from': -999.9, 'weight_change_to': 999.9, 'date_from': None, 'date_to': None, 'places': [], 'exclude_places': [], 'enable_bracket_filter': False, 'bracket_from': 1, 'bracket_to': 8, 'enable_horse_filter': False, 'horse_from': 1, 'horse_to': 18, 'enable_weight_filter': False, 'weight_from': 0.0, 'weight_to': 999.9, 'page_size': 50, 'page_number': 1, 'enable_distance_filter': False, 'enable_previous_distance_filter': False, 'enable_interval_days_filter': False, 'race_class_id': None, 'breeding_region_id': None}




def initialize_filter_defaults(owner_id):
    defaults = get_filter_defaults()
    defaults.update(
        {
            "new_title": "",
            "active_filter_title": "",
            "load_version": 0,
        }
    )

    for key_name, default_value in defaults.items():
        state_key = saved_filter_key(owner_id, key_name)

        if state_key not in st.session_state:
            st.session_state[state_key] = default_value


def initialize_second_filter_defaults(owner_id):
    defaults = get_filter_defaults()
    defaults.update(
        {
            "enabled": False,
            "load_version": 0,
        }
    )

    for key_name, default_value in defaults.items():
        state_key = second_filter_key(owner_id, key_name)

        if state_key not in st.session_state:
            st.session_state[state_key] = default_value


def reset_filter_values(owner_id):
    defaults = get_filter_defaults()
    defaults['active_filter_title'] = ''
    selectbox_fields = ['horse_id', 'horse_owner_id', 'jockey_id', 'previous_jockey_id', 'trainer_id', 'breeding_farm_id', 'stallion_id', 'broodmare_sire_id', 'previous_venue_id', 'race_name_id', 'race_class_id', 'breeding_region_id']
    for key_name, default_value in defaults.items():
        st.session_state[saved_filter_key(owner_id, key_name)] = default_value
    for field_name in selectbox_fields:
        st.session_state[filter_selectbox_key(owner_id, field_name)] = None
        st.session_state[filter_widget_load_version_key(owner_id, field_name)] = st.session_state[filter_load_version_key(owner_id)]
    _bd_reset_search_options(owner_id, 'first')



def reset_second_filter_values(owner_id):
    defaults = get_filter_defaults()
    selectbox_fields = ['horse_id', 'horse_owner_id', 'jockey_id', 'previous_jockey_id', 'trainer_id', 'breeding_farm_id', 'stallion_id', 'broodmare_sire_id', 'previous_venue_id', 'race_name_id', 'race_class_id']
    for key_name, default_value in defaults.items():
        st.session_state[second_filter_key(owner_id, key_name)] = default_value
    for field_name in selectbox_fields:
        st.session_state[second_filter_selectbox_key(owner_id, field_name)] = None
        st.session_state[second_filter_widget_load_version_key(owner_id, field_name)] = st.session_state[second_filter_load_version_key(owner_id)]
    _bd_reset_search_options(owner_id, 'second')



def render_filter_selectbox(
    label,
    owner_id,
    field_name,
    option_ids,
    option_labels,
):
    widget_key = filter_selectbox_key(owner_id, field_name)
    filter_state_key = saved_filter_key(owner_id, field_name)
    load_version = st.session_state[filter_load_version_key(owner_id)]
    widget_version_key = filter_widget_load_version_key(owner_id, field_name)

    if st.session_state.get(widget_version_key) != load_version:
        loaded_value = st.session_state.get(filter_state_key)

        st.session_state[widget_key] = (
            loaded_value if loaded_value in option_ids else None
        )
        st.session_state[widget_version_key] = load_version

    if widget_key not in st.session_state:
        initial_value = st.session_state.get(filter_state_key)
        st.session_state[widget_key] = (
            initial_value if initial_value in option_ids else None
        )
        st.session_state[widget_version_key] = load_version

    selected_id = st.selectbox(
        label,
        option_ids,
        format_func=lambda selected_option_id: option_labels[
            option_ids.index(selected_option_id)
        ],
        key=widget_key,
    )

    st.session_state[filter_state_key] = selected_id

    return selected_id


def render_second_filter_selectbox(
    label,
    owner_id,
    field_name,
    option_ids,
    option_labels,
):
    widget_key = second_filter_selectbox_key(owner_id, field_name)
    filter_state_key = second_filter_key(owner_id, field_name)
    load_version = st.session_state[second_filter_load_version_key(owner_id)]
    widget_version_key = second_filter_widget_load_version_key(
        owner_id,
        field_name,
    )

    if st.session_state.get(widget_version_key) != load_version:
        loaded_value = st.session_state.get(filter_state_key)

        st.session_state[widget_key] = (
            loaded_value if loaded_value in option_ids else None
        )
        st.session_state[widget_version_key] = load_version

    if widget_key not in st.session_state:
        initial_value = st.session_state.get(filter_state_key)
        st.session_state[widget_key] = (
            initial_value if initial_value in option_ids else None
        )
        st.session_state[widget_version_key] = load_version

    selected_id = st.selectbox(
        label,
        option_ids,
        format_func=lambda selected_option_id: option_labels[
            option_ids.index(selected_option_id)
        ],
        key=widget_key,
    )

    st.session_state[filter_state_key] = selected_id

    return selected_id


def checklist_to_export_rows(checklists, criteria_items=None):
    criteria_names = []

    if criteria_items:
        criteria_names = [
            criterion["criteria_name"]
            for criterion in criteria_items
        ]

    rows = []

    for entry in checklists:
        checklist_map = entry.get("checklist") or {}

        checked_criteria = [
            criterion
            for criterion, checked in checklist_map.items()
            if checked
        ]

        row = {
            "id": entry.get("id"),
            "horse_name": entry.get("horse_name", ""),
            "horse_owner_name": entry.get("horse_owner_name", ""),
            "jockey_name": entry.get("jockey_name", ""),
            "previous_jockey_name": entry.get("previous_jockey_name", ""),
            "trainer_name": entry.get("trainer_name", ""),
            "breeding_farm_name": entry.get("breeding_farm_name", ""),
            "stallion_name": entry.get("stallion_name", ""),
            "broodmare_sire_name": entry.get("broodmare_sire_name", ""),
            "venue_name": entry.get("venue_name", ""),
            "previous_venue_name": entry.get("previous_venue_name", ""),
            "race_name": entry.get("race_name", ""),
            "distance": entry.get("distance"),
            "previous_distance": entry.get("previous_distance"),
            "date_of_race": entry.get("date_of_race", ""),
            "previous_race_date": entry.get("previous_race_date", ""),
            "interval_days": entry.get("interval_days"),
            "weight_change": entry.get("weight_change"),
            "memo": entry.get("memo", ""),
            "finished_place": entry.get("finished_place", ""),
            "program_number": entry.get("program_number"),
            "number_of_horses": entry.get("number_of_horses"),
            "odds": entry.get("odds"),
            "prize": entry.get("prize"),
            "bracket_number": entry.get("bracket_number"),
            "horse_number": entry.get("horse_number"),
            "horse_weight": entry.get("horse_weight"),
            "checked_criteria": " | ".join(checked_criteria),
        }

        for criterion_name in criteria_names:
            row[f"criteria__{criterion_name}"] = (
                1 if checklist_map.get(criterion_name, False) else 0
            )

        rows.append(row)

    return rows


def build_csv_download_bytes(
    filtered_checklists,
    criteria_items=None,
    encoding="utf-8-sig",
):
    export_rows = checklist_to_export_rows(
        filtered_checklists,
        criteria_items,
    )
    df = pd.DataFrame(export_rows)

    if df.empty:
        columns = [
            "id",
            "horse_name",
            "horse_owner_name",
            "jockey_name",
            "previous_jockey_name",
            "trainer_name",
            "breeding_farm_name",
            "stallion_name",
            "broodmare_sire_name",
            "venue_name",
            "previous_venue_name",
            "race_name",
            "distance",
            "previous_distance",
            "date_of_race",
            "previous_race_date",
            "interval_days",
            "weight_change",
            "memo",
            "finished_place",
            "program_number",
            "number_of_horses",
            "odds",
            "prize",
            "bracket_number",
            "horse_number",
            "horse_weight",
            "checked_criteria",
        ]

        if criteria_items:
            columns.extend(
                f"criteria__{criterion['criteria_name']}"
                for criterion in criteria_items
            )

        df = pd.DataFrame(columns=columns)

    return df.to_csv(index=False).encode(encoding, errors="replace")


def build_import_template_bytes(criteria_items):
    columns = [
        "id",
        "horse_name",
        "horse_owner_name",
        "jockey_name",
        "previous_jockey_name",
        "trainer_name",
        "breeding_farm_name",
        "stallion_name",
        "broodmare_sire_name",
        "venue_name",
        "previous_venue_name",
        "race_name",
        "distance",
        "previous_distance",
        "date_of_race",
        "previous_race_date",
        "interval_days",
        "weight_change",
        "memo",
        "finished_place",
        "program_number",
        "number_of_horses",
        "odds",
        "prize",
        "bracket_number",
        "horse_number",
        "horse_weight",
        "checked_criteria",
    ]

    criteria_columns = [
        f"criteria__{criterion['criteria_name']}"
        for criterion in criteria_items
    ]

    columns.extend(criteria_columns)

    sample_row = {
        "id": "",
        "horse_name": "Sample Horse A",
        "horse_owner_name": "Sample Horse Owner",
        "jockey_name": "Sample Jockey",
        "previous_jockey_name": "",
        "trainer_name": "Sample Trainer",
        "breeding_farm_name": "",
        "stallion_name": "Sample Stallion",
        "broodmare_sire_name": "",
        "venue_name": "東京",
        "previous_venue_name": "中山",
        "race_name": "Sample Race",
        "distance": 1600,
        "previous_distance": 1800,
        "date_of_race": "2025-04-01",
        "previous_race_date": "2025-03-02",
        "interval_days": 30,
        "weight_change": -4.0,
        "memo": "Sample memo",
        "finished_place": "",
        "program_number": 11,
        "number_of_horses": 18,
        "odds": 5.8,
        "prize": 10000000,
        "bracket_number": 3,
        "horse_number": 5,
        "horse_weight": 480,
        "checked_criteria": "",
    }

    for criterion_column in criteria_columns:
        sample_row[criterion_column] = 0

    if criteria_columns:
        sample_row[criteria_columns[0]] = 1

    sample_df = pd.DataFrame([sample_row], columns=columns)

    return sample_df.to_csv(index=False).encode("utf-8-sig")


# -------------------------------------------------
# Authentication
# -------------------------------------------------
def register_user(username, display_name, password, invitation_code):
    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("SELECT id FROM users WHERE username = ?", (username,))
        if cursor.fetchone():
            return False, "Username already exists."

        cursor.execute(
            "SELECT used FROM invitation_codes WHERE code = ?",
            (invitation_code,),
        )
        code_row = cursor.fetchone()

        if not code_row:
            return False, "Invalid invitation code."

        if code_row["used"]:
            return False, "Invitation code has already been used."

        hashed_password = bcrypt.hashpw(
            password.encode("utf-8"),
            bcrypt.gensalt(),
        ).decode("utf-8")

        cursor.execute(
            """
            INSERT INTO users (username, display_name, password)
            VALUES (?, ?, ?)
            """,
            (username, display_name, hashed_password),
        )

        cursor.execute(
            "UPDATE invitation_codes SET used = 1 WHERE code = ?",
            (invitation_code,),
        )

        conn.commit()
        return True, "Registration successful!"

    except sqlite3.Error as error:
        conn.rollback()
        return False, f"Registration error: {error}"

    finally:
        conn.close()


def login_user(username, password):
    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        cursor.execute(
            "SELECT id, display_name, password FROM users WHERE username = ?",
            (username,),
        )
        user = cursor.fetchone()

        if user and bcrypt.checkpw(
            password.encode("utf-8"),
            user["password"].encode("utf-8"),
        ):
            return True, user["display_name"], user["id"]

        return False, None, None

    finally:
        conn.close()


def change_user_password(owner_id, current_password, new_password):
    if not current_password:
        return False, "Please enter your current password."

    if not new_password:
        return False, "Please enter a new password."

    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        cursor.execute(
            "SELECT password FROM users WHERE id = ?",
            (owner_id,),
        )
        user = cursor.fetchone()

        if not user:
            return False, "User account was not found."

        if not bcrypt.checkpw(
            current_password.encode("utf-8"),
            user["password"].encode("utf-8"),
        ):
            return False, "Your current password is incorrect."

        if bcrypt.checkpw(
            new_password.encode("utf-8"),
            user["password"].encode("utf-8"),
        ):
            return False, "Your new password must be different from your current password."

        new_hashed_password = bcrypt.hashpw(
            new_password.encode("utf-8"),
            bcrypt.gensalt(),
        ).decode("utf-8")

        cursor.execute(
            """
            UPDATE users
            SET password = ?
            WHERE id = ?
            """,
            (new_hashed_password, owner_id),
        )

        conn.commit()
        return True, "Password changed successfully."

    except sqlite3.Error as error:
        conn.rollback()
        return False, f"Password change error: {error}"

    finally:
        conn.close()


def add_invitation_code(code):
    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        cursor.execute(
            "INSERT INTO invitation_codes (code, used) VALUES (?, 0)",
            (code,),
        )
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


# -------------------------------------------------
# Saved filter database functions
# -------------------------------------------------
def get_saved_filters(owner_id):
    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        cursor.execute(
            """
            SELECT id, title, filter_data, created_at
            FROM saved_filters
            WHERE owner_id = ?
            ORDER BY title COLLATE NOCASE, id DESC
            """,
            (owner_id,),
        )

        saved_filters = []

        for row in cursor.fetchall():
            saved_filters.append(
                {
                    "id": row["id"],
                    "title": row["title"],
                    "filter_data": safe_json_loads(row["filter_data"]),
                    "created_at": row["created_at"],
                }
            )

        return saved_filters

    finally:
        conn.close()


def save_filter(owner_id, title, filter_data):
    title = clean_text(title)

    if not title:
        return False, "Please enter a title for the saved filter."

    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        cursor.execute(
            """
            INSERT INTO saved_filters (owner_id, title, filter_data)
            VALUES (?, ?, ?)
            """,
            (
                owner_id,
                title,
                json.dumps(filter_data, ensure_ascii=False),
            ),
        )
        conn.commit()
        return True, "Filter saved!"

    except sqlite3.IntegrityError:
        return False, "A saved filter with this title already exists."

    except sqlite3.Error as error:
        conn.rollback()
        return False, f"Database error: {error}"

    finally:
        conn.close()


def delete_saved_filter(saved_filter_id, owner_id):
    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        cursor.execute(
            """
            DELETE FROM saved_filters
            WHERE id = ? AND owner_id = ?
            """,
            (saved_filter_id, owner_id),
        )
        conn.commit()

        if cursor.rowcount == 0:
            return False, "Saved filter was not found."

        return True, "Saved filter deleted!"

    except sqlite3.Error as error:
        conn.rollback()
        return False, f"Database error: {error}"

    finally:
        conn.close()


def build_saved_filters_backup_bytes(owner_id):
    saved_filters = get_saved_filters(owner_id)

    backup_data = {
        "backup_type": "horse_checklist_saved_filters",
        "backup_version": 1,
        "exported_at": datetime.now().isoformat(timespec="seconds"),
        "filters": [
            {
                "title": saved_filter["title"],
                "filter_data": saved_filter["filter_data"],
                "created_at": saved_filter["created_at"],
            }
            for saved_filter in saved_filters
        ],
    }

    return json.dumps(
        backup_data,
        ensure_ascii=False,
        indent=2,
    ).encode("utf-8")


def import_saved_filters_backup(owner_id, uploaded_file):
    try:
        file_content = uploaded_file.getvalue().decode("utf-8-sig")
        backup_data = json.loads(file_content)
    except UnicodeDecodeError:
        return False, "The backup file must be UTF-8 encoded JSON.", 0, 0
    except json.JSONDecodeError:
        return False, "Invalid backup file. Please upload a JSON filter backup.", 0, 0

    if not isinstance(backup_data, dict):
        return False, "Invalid backup file format.", 0, 0

    if backup_data.get("backup_type") != "horse_checklist_saved_filters":
        return False, "This file is not a saved filters backup.", 0, 0

    filters = backup_data.get("filters")

    if not isinstance(filters, list):
        return False, "Invalid backup file: filters list is missing.", 0, 0

    conn = get_db_connection()
    cursor = conn.cursor()

    imported_count = 0
    skipped_count = 0

    try:
        for item in filters:
            if not isinstance(item, dict):
                skipped_count += 1
                continue

            title = clean_text(item.get("title"))
            filter_data = item.get("filter_data")

            if not title or not isinstance(filter_data, dict):
                skipped_count += 1
                continue

            cursor.execute(
                """
                SELECT id
                FROM saved_filters
                WHERE owner_id = ? AND title = ?
                """,
                (owner_id, title),
            )

            if cursor.fetchone():
                skipped_count += 1
                continue

            created_at = clean_text(item.get("created_at"))

            if created_at:
                cursor.execute(
                    """
                    INSERT INTO saved_filters (
                        owner_id,
                        title,
                        filter_data,
                        created_at
                    )
                    VALUES (?, ?, ?, ?)
                    """,
                    (
                        owner_id,
                        title,
                        json.dumps(filter_data, ensure_ascii=False),
                        created_at,
                    ),
                )
            else:
                cursor.execute(
                    """
                    INSERT INTO saved_filters (
                        owner_id,
                        title,
                        filter_data
                    )
                    VALUES (?, ?, ?)
                    """,
                    (
                        owner_id,
                        title,
                        json.dumps(filter_data, ensure_ascii=False),
                    ),
                )

            imported_count += 1

        conn.commit()

        return (
            True,
            "Saved filters import completed.",
            imported_count,
            skipped_count,
        )

    except sqlite3.Error as error:
        conn.rollback()
        return False, f"Database error: {error}", imported_count, skipped_count

    finally:
        conn.close()


def collect_current_filter_data(owner_id):

    def get_value(key, default=None):
        return st.session_state.get(saved_filter_key(owner_id, key), default)
    date_from = get_value('date_from')
    date_to = get_value('date_to')
    return {'horse_id': get_value('horse_id', None), 'horse_owner_id': get_value('horse_owner_id', None), 'jockey_id': get_value('jockey_id', None), 'previous_jockey_id': get_value('previous_jockey_id', None), 'trainer_id': get_value('trainer_id', None), 'breeding_farm_id': get_value('breeding_farm_id', None), 'stallion_id': get_value('stallion_id', None), 'broodmare_sire_id': get_value('broodmare_sire_id', None), 'venue_ids': get_value('venue_ids', []), 'previous_venue_id': get_value('previous_venue_id', None), 'race_name_id': get_value('race_name_id', None), 'memo_keyword': get_value('memo_keyword', ''), 'program_number': get_value('program_number', 0), 'number_of_horses': get_value('number_of_horses', 0), 'odds_from': get_value('odds_from', 0.0), 'odds_to': get_value('odds_to', 999.9), 'prize_from': get_value('prize_from', 0.0), 'prize_to': get_value('prize_to', 2000000000.0), 'criteria_filters': get_value('criteria', []), 'criteria_mode': get_value('criteria_mode', 'AND'), 'distance_from': get_value('distance_from', 0), 'distance_to': get_value('distance_to', 5000), 'previous_distance_from': get_value('previous_distance_from', 0), 'previous_distance_to': get_value('previous_distance_to', 5000), 'interval_days_from': get_value('interval_days_from', 0), 'interval_days_to': get_value('interval_days_to', 9999), 'enable_weight_change_filter': get_value('enable_weight_change_filter', False), 'weight_change_from': get_value('weight_change_from', -999.9), 'weight_change_to': get_value('weight_change_to', 999.9), 'date_from': date_from.isoformat() if isinstance(date_from, date) else None, 'date_to': date_to.isoformat() if isinstance(date_to, date) else None, 'finished_places': get_value('places', []), 'exclude_finished_places': get_value('exclude_places', []), 'enable_bracket_filter': get_value('enable_bracket_filter', False), 'bracket_from': get_value('bracket_from', 1), 'bracket_to': get_value('bracket_to', 8), 'enable_horse_filter': get_value('enable_horse_filter', False), 'horse_from': get_value('horse_from', 1), 'horse_to': get_value('horse_to', 18), 'enable_weight_filter': get_value('enable_weight_filter', False), 'weight_from': get_value('weight_from', 0.0), 'weight_to': get_value('weight_to', 999.9), 'enable_distance_filter': get_value('enable_distance_filter', False), 'enable_previous_distance_filter': get_value('enable_previous_distance_filter', False), 'enable_interval_days_filter': get_value('enable_interval_days_filter', False), 'race_class_id': get_value('race_class_id', None), 'breeding_region_id': get_value('breeding_region_id', None)}




def apply_saved_filter_to_session(owner_id, filter_data, filter_title=''):
    reset_filter_values(owner_id)

    def set_value(key, value):
        st.session_state[saved_filter_key(owner_id, key)] = value
    set_value('enable_distance_filter', bool(filter_data.get('enable_distance_filter', False)))
    set_value('enable_previous_distance_filter', bool(filter_data.get('enable_previous_distance_filter', False)))
    set_value('enable_interval_days_filter', bool(filter_data.get('enable_interval_days_filter', False)))
    date_from = parse_race_date(filter_data.get('date_from'))
    date_to = parse_race_date(filter_data.get('date_to'))
    saved_venue_ids = filter_data.get('venue_ids')
    if not isinstance(saved_venue_ids, list):
        legacy_venue_id = filter_data.get('venue_id')
        saved_venue_ids = [legacy_venue_id] if legacy_venue_id is not None else []
    set_value('horse_id', filter_data.get('horse_id'))
    set_value('horse_owner_id', filter_data.get('horse_owner_id'))
    set_value('jockey_id', filter_data.get('jockey_id'))
    set_value('previous_jockey_id', filter_data.get('previous_jockey_id'))
    set_value('trainer_id', filter_data.get('trainer_id'))
    set_value('breeding_farm_id', filter_data.get('breeding_farm_id'))
    set_value('stallion_id', filter_data.get('stallion_id'))
    set_value('broodmare_sire_id', filter_data.get('broodmare_sire_id'))
    set_value('venue_ids', saved_venue_ids)
    set_value('previous_venue_id', filter_data.get('previous_venue_id'))
    set_value('race_name_id', filter_data.get('race_name_id'))
    set_value('memo_keyword', filter_data.get('memo_keyword', ''))
    set_value('program_number', int(filter_data.get('program_number', 0) or 0))
    set_value('number_of_horses', int(filter_data.get('number_of_horses', 0) or 0))
    set_value('odds_from', float(filter_data.get('odds_from', 0.0) or 0.0))
    set_value('odds_to', float(filter_data.get('odds_to', 999.9) or 999.9))
    set_value('prize_from', float(filter_data.get('prize_from', 0.0) or 0.0))
    set_value('prize_to', float(filter_data.get('prize_to', 2000000000.0) or 2000000000.0))
    set_value('criteria', filter_data.get('criteria_filters', []) or [])
    set_value('criteria_mode', filter_data.get('criteria_mode', 'AND'))
    set_value('distance_from', int(filter_data.get('distance_from', 0) or 0))
    set_value('distance_to', int(filter_data.get('distance_to', 5000) or 5000))
    set_value('previous_distance_from', int(filter_data.get('previous_distance_from', 0) or 0))
    set_value('previous_distance_to', int(filter_data.get('previous_distance_to', 5000) or 5000))
    set_value('interval_days_from', int(filter_data.get('interval_days_from', 0) or 0))
    set_value('interval_days_to', int(filter_data.get('interval_days_to', 9999) or 9999))
    set_value('enable_weight_change_filter', bool(filter_data.get('enable_weight_change_filter', False)))
    set_value('weight_change_from', float(filter_data.get('weight_change_from') if filter_data.get('weight_change_from') is not None else -999.9))
    set_value('weight_change_to', float(filter_data.get('weight_change_to') if filter_data.get('weight_change_to') is not None else 999.9))
    set_value('date_from', date_from)
    set_value('date_to', date_to)
    set_value('places', filter_data.get('finished_places', []) or [])
    set_value('exclude_places', filter_data.get('exclude_finished_places', []) or [])
    set_value('enable_bracket_filter', bool(filter_data.get('enable_bracket_filter', False)))
    set_value('bracket_from', int(filter_data.get('bracket_from', 1) or 1))
    set_value('bracket_to', int(filter_data.get('bracket_to', 8) or 8))
    set_value('enable_horse_filter', bool(filter_data.get('enable_horse_filter', False)))
    set_value('horse_from', int(filter_data.get('horse_from', 1) or 1))
    set_value('horse_to', int(filter_data.get('horse_to', 18) or 18))
    set_value('enable_weight_filter', bool(filter_data.get('enable_weight_filter', False)))
    set_value('weight_from', float(filter_data.get('weight_from', 0.0) or 0.0))
    set_value('weight_to', float(filter_data.get('weight_to', 999.9) or 999.9))
    set_value('active_filter_title', clean_text(filter_title))
    st.session_state[filter_load_version_key(owner_id)] += 1
    set_value('race_class_id', filter_data.get('race_class_id'))
    set_value('breeding_region_id', filter_data.get('breeding_region_id'))




# -------------------------------------------------
# Template table helpers
# -------------------------------------------------
TEMPLATE_CONFIG = {
    "horse": ("horses", "horse_name"),
    "horse_owner": ("horse_owners", "horse_owner_name"),
    "jockey": ("jockeys", "jockey_name"),
    "trainer": ("trainers", "trainer_name"),
    "breeding_farm": ("breeding_farms", "breeding_farm_name"),
    "breeding_region": ("breeding_regions", "breeding_region_name"),
    "stallion": ("stallions", "stallion_name"),
    "venue": ("venues", "venue_name"),
    "race_name": ("race_names", "race_name"),
    "criteria": ("criteria", "criteria_name"),
}


def get_template_items(template_type, owner_id):
    table_name, name_column = TEMPLATE_CONFIG[template_type]

    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        cursor.execute(
            f"""
            SELECT id, {name_column}
            FROM {table_name}
            WHERE owner_id = ?
            ORDER BY {name_column} COLLATE NOCASE
            """,
            (owner_id,),
        )

        return [
            {"id": row["id"], name_column: row[name_column]}
            for row in cursor.fetchall()
        ]
    finally:
        conn.close()


def add_template_item(template_type, owner_id, value):
    table_name, name_column = TEMPLATE_CONFIG[template_type]
    value = clean_text(value)

    if not value:
        return False, "Please enter a name."

    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        cursor.execute(
            f"""
            INSERT INTO {table_name} (owner_id, {name_column})
            VALUES (?, ?)
            """,
            (owner_id, value),
        )
        conn.commit()
        return True, "Saved!"
    except sqlite3.IntegrityError:
        return False, "This name is already registered."
    except sqlite3.Error as error:
        conn.rollback()
        return False, f"Database error: {error}"
    finally:
        conn.close()


def update_template_item(template_type, item_id, owner_id, new_value):
    table_name, name_column = TEMPLATE_CONFIG[template_type]
    new_value = clean_text(new_value)

    if not new_value:
        return False, "Please enter a name."

    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        cursor.execute(
            f"""
            SELECT id
            FROM {table_name}
            WHERE owner_id = ? AND {name_column} = ? AND id != ?
            """,
            (owner_id, new_value, item_id),
        )

        if cursor.fetchone():
            return False, "Another item with the same name already exists."

        cursor.execute(
            f"""
            UPDATE {table_name}
            SET {name_column} = ?
            WHERE id = ? AND owner_id = ?
            """,
            (new_value, item_id, owner_id),
        )

        conn.commit()
        return True, "Updated!"

    except sqlite3.Error as error:
        conn.rollback()
        return False, f"Database error: {error}"

    finally:
        conn.close()


def delete_template_item(template_type, item_id, owner_id):
    table_name, _ = TEMPLATE_CONFIG[template_type]

    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        cursor.execute(
            f"DELETE FROM {table_name} WHERE id = ? AND owner_id = ?",
            (item_id, owner_id),
        )
        conn.commit()
        return True, "Deleted!"
    except sqlite3.Error as error:
        conn.rollback()
        return False, f"Database error: {error}"
    finally:
        conn.close()


def get_user_horses(owner_id):
    return get_template_items("horse", owner_id)


def get_user_horse_owners(owner_id):
    return get_template_items("horse_owner", owner_id)


def get_user_jockeys(owner_id):
    return get_template_items("jockey", owner_id)


def get_user_trainers(owner_id):
    return get_template_items("trainer", owner_id)


def get_user_breeding_farms(owner_id):
    return get_template_items("breeding_farm", owner_id)


def get_user_stallions(owner_id):
    return get_template_items("stallion", owner_id)


def get_user_venues(owner_id):
    return get_template_items("venue", owner_id)


def get_user_race_names(owner_id):
    return get_template_items("race_name", owner_id)


def get_user_criteria(owner_id):
    return get_template_items("criteria", owner_id)


def find_or_create_template_item(template_type, owner_id, value):
    _, name_column = TEMPLATE_CONFIG[template_type]
    value = clean_text(value)

    if not value:
        return None

    items = get_template_items(template_type, owner_id)

    existing = next(
        (
            item
            for item in items
            if clean_text(item[name_column]).casefold() == value.casefold()
        ),
        None,
    )

    if existing:
        return existing["id"]

    success, _ = add_template_item(template_type, owner_id, value)

    if not success:
        items = get_template_items(template_type, owner_id)
        existing = next(
            (
                item
                for item in items
                if clean_text(item[name_column]).casefold() == value.casefold()
            ),
            None,
        )
        return existing["id"] if existing else None

    items = get_template_items(template_type, owner_id)

    created = next(
        (
            item
            for item in items
            if clean_text(item[name_column]).casefold() == value.casefold()
        ),
        None,
    )

    return created["id"] if created else None


def find_template_item_id(template_type, owner_id, value):
    _, name_column = TEMPLATE_CONFIG[template_type]
    value = clean_text(value)

    if not value:
        return None

    items = get_template_items(template_type, owner_id)

    found = next(
        (
            item
            for item in items
            if clean_text(item[name_column]).casefold() == value.casefold()
        ),
        None,
    )

    return found["id"] if found else None


# -------------------------------------------------
# Checklist database functions
# -------------------------------------------------
def add_checklist(owner_id, horse_id, horse_owner_id, jockey_id, previous_jockey_id, trainer_id, breeding_farm_id, stallion_id, broodmare_sire_id, venue_id, previous_venue_id, race_name_id, distance, previous_distance, date_of_race, previous_race_date, weight_change, memo, finished_place, checklist_data, program_number=None, number_of_horses=None, odds=None, prize=None, bracket_number=None, horse_number=None, horse_weight=None, *, race_class_id=_RF_UNSET):
    race_class_id = _rf_resolve_class(owner_id, None, race_class_id)
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        normalized_date_of_race = normalize_date(date_of_race)
        normalized_previous_race_date = normalize_date(previous_race_date)
        if not normalized_date_of_race:
            return (False, 'Date of race is required.')
        if normalized_previous_race_date and calculate_interval_days(normalized_date_of_race, normalized_previous_race_date) is None:
            return (False, 'Previous race date cannot be after the current race date.')
        if horse_id is not None:
            cursor.execute('\n                SELECT id\n                FROM checklists\n                WHERE owner_id = ? AND horse_id = ? AND date_of_race = ?\n                ', (owner_id, horse_id, normalized_date_of_race))
            if cursor.fetchone():
                return (False, 'A checklist for this horse and race date is already registered.')
        interval_days = calculate_interval_days(normalized_date_of_race, normalized_previous_race_date)
        checklist_json = json.dumps(checklist_data, ensure_ascii=False) if checklist_data else None
        cursor.execute('\n            INSERT INTO checklists (\n                owner_id,\n                horse_id,\n                horse_owner_id,\n                jockey_id,\n                previous_jockey_id,\n                trainer_id,\n                breeding_farm_id,\n                stallion_id,\n                broodmare_sire_id,\n                venue_id,\n                previous_venue_id,\n                race_name_id,\n                distance,\n                previous_distance,\n                date_of_race,\n                previous_race_date,\n                interval_days,\n                weight_change,\n                memo,\n                finished_place,\n                checklist,\n                program_number,\n                number_of_horses,\n                odds,\n                prize,\n                bracket_number,\n                horse_number,\n                horse_weight, race_class_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)\n            ', (owner_id, horse_id, horse_owner_id, jockey_id, previous_jockey_id, trainer_id, breeding_farm_id, stallion_id, broodmare_sire_id, venue_id, previous_venue_id, race_name_id, distance, previous_distance, normalized_date_of_race, normalized_previous_race_date, interval_days, weight_change, memo, finished_place, checklist_json, program_number, number_of_horses, odds, prize, bracket_number, horse_number, horse_weight, race_class_id))
        conn.commit()
        return (True, 'Checklist saved!')
    except sqlite3.IntegrityError:
        return (False, 'A checklist for this horse and race date is already registered.')
    except sqlite3.Error as error:
        conn.rollback()
        return (False, f'Database error: {error}')
    finally:
        conn.close()



def update_checklist(checklist_id, owner_id, horse_id, horse_owner_id, jockey_id, previous_jockey_id, trainer_id, breeding_farm_id, stallion_id, broodmare_sire_id, venue_id, previous_venue_id, race_name_id, distance, previous_distance, date_of_race, previous_race_date, weight_change, memo, finished_place, program_number, number_of_horses, odds, prize, checklist_data, bracket_number=None, horse_number=None, horse_weight=None, *, race_class_id=_RF_UNSET, _review_new_references=None):
    race_class_id = _rf_resolve_class(owner_id, checklist_id, race_class_id)
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        normalized_date_of_race = normalize_date(date_of_race)
        normalized_previous_race_date = normalize_date(previous_race_date)
        if not normalized_date_of_race:
            return (False, 'Date of race is required.')
        if normalized_previous_race_date and calculate_interval_days(normalized_date_of_race, normalized_previous_race_date) is None:
            return (False, 'Previous race date cannot be after the current race date.')
        _cru_ids = _cru_resolve(cursor, owner_id, checklist_id, _review_new_references, {'horse_id': horse_id, 'horse_owner_id': horse_owner_id, 'jockey_id': jockey_id, 'previous_jockey_id': previous_jockey_id, 'trainer_id': trainer_id, 'breeding_farm_id': breeding_farm_id, 'stallion_id': stallion_id, 'broodmare_sire_id': broodmare_sire_id, 'venue_id': venue_id, 'previous_venue_id': previous_venue_id, 'race_name_id': race_name_id, 'race_class_id': race_class_id})
        horse_id = _cru_ids['horse_id']
        horse_owner_id = _cru_ids['horse_owner_id']
        jockey_id = _cru_ids['jockey_id']
        previous_jockey_id = _cru_ids['previous_jockey_id']
        trainer_id = _cru_ids['trainer_id']
        breeding_farm_id = _cru_ids['breeding_farm_id']
        stallion_id = _cru_ids['stallion_id']
        broodmare_sire_id = _cru_ids['broodmare_sire_id']
        venue_id = _cru_ids['venue_id']
        previous_venue_id = _cru_ids['previous_venue_id']
        race_name_id = _cru_ids['race_name_id']
        race_class_id = _cru_ids['race_class_id']
        if horse_id is not None:
            cursor.execute('\n                SELECT id\n                FROM checklists\n                WHERE owner_id = ?\n                  AND horse_id = ?\n                  AND date_of_race = ?\n                  AND id != ?\n                ', (owner_id, horse_id, normalized_date_of_race, checklist_id))
            if cursor.fetchone():
                return (False, 'Another checklist for this horse and race date is already registered.')
        interval_days = calculate_interval_days(normalized_date_of_race, normalized_previous_race_date)
        checklist_json = json.dumps(checklist_data, ensure_ascii=False) if checklist_data else None
        cursor.execute('\n            UPDATE checklists\n            SET\n                horse_id = ?,\n                horse_owner_id = ?,\n                jockey_id = ?,\n                previous_jockey_id = ?,\n                trainer_id = ?,\n                breeding_farm_id = ?,\n                stallion_id = ?,\n                broodmare_sire_id = ?,\n                venue_id = ?,\n                previous_venue_id = ?,\n                race_name_id = ?,\n                distance = ?,\n                previous_distance = ?,\n                date_of_race = ?,\n                previous_race_date = ?,\n                interval_days = ?,\n                weight_change = ?,\n                memo = ?,\n                finished_place = ?,\n                checklist = ?,\n                program_number = ?,\n                number_of_horses = ?,\n                odds = ?,\n                prize = ?,\n                bracket_number = ?,\n                horse_number = ?,\n                horse_weight = ?, race_class_id=? WHERE id = ? AND owner_id = ?\n            ', (horse_id, horse_owner_id, jockey_id, previous_jockey_id, trainer_id, breeding_farm_id, stallion_id, broodmare_sire_id, venue_id, previous_venue_id, race_name_id, distance, previous_distance, normalized_date_of_race, normalized_previous_race_date, interval_days, weight_change, memo, finished_place, checklist_json, program_number, number_of_horses, odds, prize, bracket_number, horse_number, horse_weight, race_class_id, checklist_id, owner_id))
        conn.commit()
        return (True, 'Checklist updated!')
    except ValueError as error:
        conn.rollback()
        return (False, str(error))
    except sqlite3.IntegrityError:
        return (False, 'Another checklist for this horse and race date is already registered.')
    except sqlite3.Error as error:
        conn.rollback()
        return (False, f'Database error: {error}')
    finally:
        conn.close()




def delete_checklist(checklist_id, owner_id):
    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        cursor.execute(
            "DELETE FROM checklists WHERE id = ? AND owner_id = ?",
            (checklist_id, owner_id),
        )
        conn.commit()
        return True, "Checklist deleted!"
    except sqlite3.Error as error:
        conn.rollback()
        return False, f"Database error: {error}"
    finally:
        conn.close()


def get_checklist_by_id(checklist_id, owner_id):
    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        cursor.execute(
            """
            SELECT id
            FROM checklists
            WHERE id = ? AND owner_id = ?
            """,
            (checklist_id, owner_id),
        )
        row = cursor.fetchone()

        return row["id"] if row else None
    finally:
        conn.close()


def find_checklist_id_by_horse_and_date(owner_id, horse_id, date_of_race):
    if horse_id is None or not date_of_race:
        return None

    normalized_date_of_race = normalize_date(date_of_race)

    if not normalized_date_of_race:
        return None

    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        cursor.execute(
            """
            SELECT id
            FROM checklists
            WHERE owner_id = ? AND horse_id = ? AND date_of_race = ?
            """,
            (owner_id, horse_id, normalized_date_of_race),
        )
        row = cursor.fetchone()

        return row["id"] if row else None
    finally:
        conn.close()


# BREEDING_REGION_V1
import functools as _br_functools


def _br_schema(conn):
    import sqlite3
    conn.execute("CREATE TABLE IF NOT EXISTS breeding_regions (id INTEGER PRIMARY KEY AUTOINCREMENT, owner_id INTEGER NOT NULL, "
                 "breeding_region_name TEXT NOT NULL, UNIQUE(owner_id, breeding_region_name))")
    conn.execute("CREATE TABLE IF NOT EXISTS horse_breeding_regions (owner_id INTEGER NOT NULL, horse_id INTEGER NOT NULL, "
                 "breeding_region_id INTEGER NOT NULL, updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, "
                 "PRIMARY KEY (owner_id, horse_id))")
    if conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='horse_profile_templates'").fetchone():
        columns = {row[1] for row in conn.execute("PRAGMA table_info(horse_profile_templates)")}
        if "breeding_region_id" not in columns:
            try:
                conn.execute("ALTER TABLE horse_profile_templates ADD COLUMN breeding_region_id INTEGER")
            except sqlite3.OperationalError:
                columns = {row[1] for row in conn.execute("PRAGMA table_info(horse_profile_templates)")}
                if "breeding_region_id" not in columns:
                    raise


def _br_migrate():
    from contextlib import closing
    with closing(get_db_connection()) as conn, conn:
        _br_schema(conn)


def _br_names(owner_id):
    return [item["breeding_region_name"] for item in get_template_items("breeding_region", owner_id)]


def _br_horse_map(owner_id):
    from contextlib import closing
    with closing(get_db_connection()) as conn:
        rows = conn.execute(
            "SELECT hr.horse_id AS horse_id, hr.breeding_region_id AS region_id, br.breeding_region_name AS name "
            "FROM horse_breeding_regions hr JOIN breeding_regions br "
            "ON br.id = hr.breeding_region_id AND br.owner_id = hr.owner_id WHERE hr.owner_id = ?", (owner_id,)).fetchall()
    return {row["horse_id"]: (row["region_id"], row["name"]) for row in rows}


def _br_set(owner_id, horse_id, region_id):
    from contextlib import closing
    with closing(get_db_connection()) as conn, conn:
        if region_id is None:
            conn.execute("DELETE FROM horse_breeding_regions WHERE owner_id = ? AND horse_id = ?", (owner_id, horse_id))
        else:
            conn.execute(
                "INSERT INTO horse_breeding_regions (owner_id, horse_id, breeding_region_id) VALUES (?, ?, ?) "
                "ON CONFLICT(owner_id, horse_id) DO UPDATE SET breeding_region_id = excluded.breeding_region_id, "
                "updated_at = CURRENT_TIMESTAMP", (owner_id, horse_id, region_id))


def _br_save_horse_region(owner_id, horse_id, name):
    name = " ".join(str(name or "").split())
    if not name or owner_id is None or horse_id is None:
        return
    region_id = find_or_create_template_item("breeding_region", owner_id, name)
    if region_id is None:
        raise ValueError(f"Could not register the breeding region: {name}")
    _br_set(owner_id, horse_id, region_id)


def _br_enrich(function):
    @_br_functools.wraps(function)
    def wrapped(owner_id, *args, **kwargs):
        records = function(owner_id, *args, **kwargs)
        mapping = _br_horse_map(owner_id)
        for entry in records:
            region = mapping.get(entry.get("horse_id"))
            entry["breeding_region_id"] = region[0] if region else None
            entry["breeding_region_name"] = region[1] if region else ""
        return records
    return wrapped


def _br_filter_options(owner_id):
    items = get_template_items("breeding_region", owner_id)
    return [None] + [item["id"] for item in items], ["(No selection)"] + [item["breeding_region_name"] for item in items]


def _br_registration_input(owner_id, horse_name, key):
    horse = " ".join(str(horse_name or "").split())
    token = key + "_horse"
    if st.session_state.get(token) != horse.casefold():
        st.session_state[token] = horse.casefold()
        horse_id = find_template_item_id("horse", owner_id, horse) if horse else None
        saved = _br_horse_map(owner_id).get(horse_id) if horse_id is not None else None
        if saved and not st.session_state.get(key):
            st.session_state[key] = saved[1]
    return _ht_reference_input("Select Breeding Region 産地 (optional)", [None] + _br_names(owner_id), key=key)


def _br_wrap_add(function, region_name):
    @_br_functools.wraps(function)
    def wrapped(*args, **kwargs):
        result = function(*args, **kwargs)
        if isinstance(result, (tuple, list)) and result and result[0] is True:
            try:
                _br_save_horse_region(kwargs.get("owner_id"), kwargs.get("horse_id"), region_name)
            except Exception as error:
                st.warning(f"The checklist was saved, but the breeding region could not be saved: {error}")
        return result
    return wrapped


def _br_template_add_field(template_type, owner_id):
    if template_type != "horse":
        return
    _ht_reference_input("Breeding Region 産地 (optional)", [None] + _br_names(owner_id), key=f"br_tpl_add_{owner_id}")


def _br_template_edit_key(owner_id, item_id):
    saved = _br_horse_map(owner_id).get(item_id)
    return f"br_tpl_edit_{owner_id}_{item_id}_{saved[0] if saved else 0}", saved


def _br_template_edit_field(template_type, owner_id, item_id):
    if template_type != "horse":
        return
    key, saved = _br_template_edit_key(owner_id, item_id)
    if key not in st.session_state:
        st.session_state[key] = saved[1] if saved else None
    _ht_reference_input("Breeding Region 産地 (optional)", [None] + _br_names(owner_id), key=key)
    if saved:
        st.checkbox("Remove saved breeding region when I press Update", key=key + "_remove")


def _br_template_add(function):
    @_br_functools.wraps(function)
    def wrapped(*args, **kwargs):
        result = function(*args, **kwargs)
        template_type = args[0] if args else kwargs.get("template_type")
        owner_id = args[1] if len(args) > 1 else kwargs.get("owner_id")
        value = args[2] if len(args) > 2 else kwargs.get("value")
        if template_type == "horse" and isinstance(result, (tuple, list)) and result and result[0] is True:
            try:
                horse_id = find_template_item_id("horse", owner_id, value)
                _br_save_horse_region(owner_id, horse_id, st.session_state.get(f"br_tpl_add_{owner_id}"))
            except Exception as error:
                st.warning(f"The horse was added, but the breeding region could not be saved: {error}")
        return result
    return wrapped


def _br_template_update(function):
    @_br_functools.wraps(function)
    def wrapped(*args, **kwargs):
        template_type = args[0] if args else kwargs.get("template_type")
        item_id = args[1] if len(args) > 1 else kwargs.get("item_id")
        owner_id = args[2] if len(args) > 2 else kwargs.get("owner_id")
        key = _br_template_edit_key(owner_id, item_id)[0] if template_type == "horse" else None
        result = function(*args, **kwargs)
        if key and isinstance(result, (tuple, list)) and result and result[0] is True:
            try:
                if st.session_state.get(key + "_remove"):
                    _br_set(owner_id, item_id, None)
                else:
                    _br_save_horse_region(owner_id, item_id, st.session_state.get(key))
            except Exception as error:
                st.warning(f"The horse was updated, but the breeding region could not be saved: {error}")
        return result
    return wrapped


def _br_editor_input(owner_id, entry):
    key = _crf_key(owner_id, entry["id"], "breeding_region_id")
    if key not in st.session_state:
        saved = _br_horse_map(owner_id).get(entry.get("horse_id"))
        st.session_state[key] = saved[1] if saved else None
    return _ht_reference_input("Breeding Region 産地 (optional)", [None] + _br_names(owner_id), key=key)


def _br_editor_save(owner_id, entry_id, name):
    from contextlib import closing
    try:
        with closing(get_db_connection()) as conn:
            row = conn.execute("SELECT horse_id FROM checklists WHERE id = ? AND owner_id = ?", (entry_id, owner_id)).fetchone()
        _br_save_horse_region(owner_id, row["horse_id"] if row else None, name)
    except Exception as error:
        st.warning(f"The checklist was updated, but the breeding region could not be saved: {error}")
    st.session_state.pop(_crf_key(owner_id, entry_id, "breeding_region_id"), None)


def _br_ht_save(function):
    @_br_functools.wraps(function)
    def wrapped(*args, **kwargs):
        template_id = function(*args, **kwargs)
        try:
            from contextlib import closing
            owner_id = st.session_state.get("user_id")
            with closing(get_db_connection()) as conn:
                row = conn.execute("SELECT horse_id, breeding_region_id FROM horse_profile_templates WHERE id = ? AND owner_id = ?",
                                   (template_id, owner_id)).fetchone()
            if row and row["breeding_region_id"] is not None:
                _br_set(owner_id, row["horse_id"], row["breeding_region_id"])
        except Exception as error:
            st.warning(f"The template was saved, but the horse's breeding region could not be updated: {error}")
        return template_id
    return wrapped


@_br_enrich
@_rf_enrich
def get_user_checklists(owner_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute('\n            SELECT\n                checklists.id,\n                checklists.horse_id,\n                horses.horse_name,\n                checklists.horse_owner_id,\n                horse_owners.horse_owner_name,\n                checklists.jockey_id,\n                jockeys.jockey_name,\n                checklists.previous_jockey_id,\n                prev_jockey.jockey_name AS previous_jockey_name,\n                checklists.trainer_id,\n                trainers.trainer_name,\n                checklists.breeding_farm_id,\n                breeding_farms.breeding_farm_name,\n                checklists.stallion_id,\n                stallions.stallion_name,\n                checklists.broodmare_sire_id,\n                broodmare_sires.stallion_name AS broodmare_sire_name,\n                checklists.venue_id,\n                venues.venue_name,\n                checklists.previous_venue_id,\n                previous_venues.venue_name AS previous_venue_name,\n                checklists.race_name_id,\n                race_names.race_name,\n                checklists.distance,\n                checklists.previous_distance,\n                checklists.date_of_race,\n                checklists.previous_race_date,\n                checklists.interval_days,\n                checklists.weight_change,\n                checklists.memo,\n                checklists.finished_place,\n                checklists.checklist,\n                checklists.program_number,\n                checklists.number_of_horses,\n                checklists.odds,\n                checklists.prize,\n                checklists.bracket_number,\n                checklists.horse_number,\n                checklists.horse_weight\n            FROM checklists\n            LEFT JOIN horses ON checklists.horse_id = horses.id\n            LEFT JOIN horse_owners\n                ON checklists.horse_owner_id = horse_owners.id\n            LEFT JOIN jockeys ON checklists.jockey_id = jockeys.id\n            LEFT JOIN jockeys AS prev_jockey\n                ON checklists.previous_jockey_id = prev_jockey.id\n            LEFT JOIN trainers ON checklists.trainer_id = trainers.id\n            LEFT JOIN breeding_farms\n                ON checklists.breeding_farm_id = breeding_farms.id\n            LEFT JOIN stallions ON checklists.stallion_id = stallions.id\n            LEFT JOIN stallions AS broodmare_sires\n                ON checklists.broodmare_sire_id = broodmare_sires.id\n            LEFT JOIN venues ON checklists.venue_id = venues.id\n            LEFT JOIN venues AS previous_venues\n                ON checklists.previous_venue_id = previous_venues.id\n            LEFT JOIN race_names ON checklists.race_name_id = race_names.id\n            WHERE checklists.owner_id = ?\n            ORDER BY checklists.date_of_race DESC, checklists.id DESC\n            ', (owner_id,))
        results = cursor.fetchall()
        checklists = []
        for row in results:
            checklists.append({'id': row['id'], 'horse_id': row['horse_id'], 'horse_name': row['horse_name'] or 'No horse selected', 'horse_owner_id': row['horse_owner_id'], 'horse_owner_name': row['horse_owner_name'] or 'No horse owner selected', 'jockey_id': row['jockey_id'], 'jockey_name': row['jockey_name'] or 'No jockey selected', 'previous_jockey_id': row['previous_jockey_id'], 'previous_jockey_name': row['previous_jockey_name'] or 'No previous jockey selected', 'trainer_id': row['trainer_id'], 'trainer_name': row['trainer_name'] or 'No trainer selected', 'breeding_farm_id': row['breeding_farm_id'], 'breeding_farm_name': row['breeding_farm_name'] or 'No breeding farm selected', 'stallion_id': row['stallion_id'], 'stallion_name': row['stallion_name'] or 'No stallion selected', 'broodmare_sire_id': row['broodmare_sire_id'], 'broodmare_sire_name': row['broodmare_sire_name'] or 'No broodmare sire selected', 'venue_id': row['venue_id'], 'venue_name': row['venue_name'] or 'No venue selected', 'previous_venue_id': row['previous_venue_id'], 'previous_venue_name': row['previous_venue_name'] or 'No previous venue selected', 'race_name_id': row['race_name_id'], 'race_name': row['race_name'] or 'No race name selected', 'distance': row['distance'], 'previous_distance': row['previous_distance'], 'date_of_race': row['date_of_race'], 'previous_race_date': row['previous_race_date'], 'interval_days': row['interval_days'], 'weight_change': row['weight_change'], 'memo': row['memo'] or '', 'finished_place': row['finished_place'] or '', 'checklist': safe_json_loads(row['checklist']), 'program_number': row['program_number'], 'number_of_horses': row['number_of_horses'], 'odds': row['odds'], 'prize': row['prize'], 'bracket_number': row['bracket_number'], 'horse_number': row['horse_number'], 'horse_weight': row['horse_weight']})
        return checklists
    finally:
        conn.close()



# -------------------------------------------------
# Import functions
# -------------------------------------------------
IMPORT_COLUMN_ALIASES = {
    "id": ["id", "checklist_id"],
    "horse_name": ["horse_name", "horse"],
    "horse_owner_name": ["horse_owner_name", "horse_owner"],
    "jockey_name": ["jockey_name", "jockey"],
    "previous_jockey_name": ["previous_jockey_name", "previous_jockey"],
    "trainer_name": ["trainer_name", "trainer"],
    "breeding_farm_name": ["breeding_farm_name", "breeding_farm"],
    "stallion_name": ["stallion_name", "stallion"],
    "broodmare_sire_name": ["broodmare_sire_name", "broodmare_sire"],
    "venue_name": ["venue_name", "venue"],
    "previous_venue_name": ["previous_venue_name", "previous_venue"],
    "race_name": ["race_name"],
    "distance": ["distance"],
    "previous_distance": ["previous_distance"],
    "date_of_race": ["date_of_race"],
    "previous_race_date": ["previous_race_date"],
    "interval_days": ["interval_days"],
    "weight_change": ["weight_change"],
    "memo": ["memo"],
    "finished_place": ["finished_place"],
    "program_number": ["program_number"],
    "number_of_horses": ["number_of_horses"],
    "odds": ["odds"],
    "prize": ["prize"],
    "bracket_number": ["bracket_number"],
    "horse_number": ["horse_number"],
    "horse_weight": ["horse_weight"],
    "checked_criteria": ["checked_criteria"],
}


def normalize_import_column_name(column_name):
    return (
        clean_text(column_name)
        .lower()
        .replace(" ", "_")
        .replace("-", "_")
    )


def get_row_value(row, normalized_columns, canonical_name, default=None):
    aliases = IMPORT_COLUMN_ALIASES.get(canonical_name, [canonical_name])

    for alias in aliases:
        if alias in normalized_columns:
            return row[normalized_columns[alias]]

    return default


def build_import_checklist_data(row, normalized_columns, criteria_items):
    criteria_names = {
        criterion["criteria_name"]
        for criterion in criteria_items
    }

    checklist_data = {}

    checked_criteria_value = get_row_value(
        row,
        normalized_columns,
        "checked_criteria",
        "",
    )

    for criterion_name in clean_text(checked_criteria_value).split("|"):
        criterion_name = clean_text(criterion_name)

        if criterion_name and criterion_name in criteria_names:
            checklist_data[criterion_name] = True

    for normalized_name, original_name in normalized_columns.items():
        if not normalized_name.startswith("criteria__"):
            continue

        criterion_name = clean_text(original_name[len("criteria__"):])

        if criterion_name and criterion_name in criteria_names:
            checklist_data[criterion_name] = parse_boolean(row[original_name])

    return checklist_data if any(checklist_data.values()) else None


def import_checklist_dataframe(owner_id, df, criteria_items):
    normalized_columns = {
        normalize_import_column_name(column_name): column_name
        for column_name in df.columns
    }

    if "horse_name" not in normalized_columns and "horse" not in normalized_columns:
        return 0, 0, 0, [
            (
                0,
                "Missing required column: horse_name (or legacy column: horse).",
            )
        ]

    if "date_of_race" not in normalized_columns:
        return 0, 0, 0, [(0, "Missing required column: date_of_race.")]

    added_count = 0
    updated_count = 0
    failed_rows = []

    for index, row in df.iterrows():
        row_number = index + 2

        try:
            checklist_id = parse_optional_int(
                get_row_value(row, normalized_columns, "id")
            )

            horse_name = clean_text(
                get_row_value(row, normalized_columns, "horse_name")
            )
            race_date = normalize_date(
                get_row_value(row, normalized_columns, "date_of_race")
            )
            previous_race_date = normalize_date(
                get_row_value(
                    row,
                    normalized_columns,
                    "previous_race_date",
                )
            )

            if not horse_name:
                failed_rows.append((row_number, "Horse name is required."))
                continue

            if not race_date:
                failed_rows.append((row_number, "Date of race is required."))
                continue

            if (
                previous_race_date
                and calculate_interval_days(race_date, previous_race_date) is None
            ):
                failed_rows.append(
                    (
                        row_number,
                        "Previous race date cannot be after the current race date.",
                    )
                )
                continue

            horse_id = find_or_create_template_item(
                "horse",
                owner_id,
                horse_name,
            )

            horse_owner_id = find_or_create_template_item(
                "horse_owner",
                owner_id,
                get_row_value(
                    row,
                    normalized_columns,
                    "horse_owner_name",
                ),
            )

            jockey_id = find_or_create_template_item(
                "jockey",
                owner_id,
                get_row_value(row, normalized_columns, "jockey_name"),
            )

            previous_jockey_id = find_or_create_template_item(
                "jockey",
                owner_id,
                get_row_value(
                    row,
                    normalized_columns,
                    "previous_jockey_name",
                ),
            )

            trainer_id = find_or_create_template_item(
                "trainer",
                owner_id,
                get_row_value(row, normalized_columns, "trainer_name"),
            )

            breeding_farm_id = find_or_create_template_item(
                "breeding_farm",
                owner_id,
                get_row_value(
                    row,
                    normalized_columns,
                    "breeding_farm_name",
                ),
            )

            stallion_id = find_or_create_template_item(
                "stallion",
                owner_id,
                get_row_value(row, normalized_columns, "stallion_name"),
            )

            broodmare_sire_id = find_or_create_template_item(
                "stallion",
                owner_id,
                get_row_value(
                    row,
                    normalized_columns,
                    "broodmare_sire_name",
                ),
            )

            venue_id = find_or_create_template_item(
                "venue",
                owner_id,
                get_row_value(row, normalized_columns, "venue_name"),
            )

            previous_venue_id = find_or_create_template_item(
                "venue",
                owner_id,
                get_row_value(
                    row,
                    normalized_columns,
                    "previous_venue_name",
                ),
            )

            race_name_id = find_or_create_template_item(
                "race_name",
                owner_id,
                get_row_value(row, normalized_columns, "race_name"),
            )

            distance = parse_optional_int(
                get_row_value(row, normalized_columns, "distance")
            )
            previous_distance = parse_optional_int(
                get_row_value(row, normalized_columns, "previous_distance")
            )
            weight_change = parse_optional_float(
                get_row_value(row, normalized_columns, "weight_change")
            )
            memo = clean_text(
                get_row_value(row, normalized_columns, "memo")
            )
            finished_place = clean_text(
                get_row_value(row, normalized_columns, "finished_place")
            )
            program_number = parse_optional_int(
                get_row_value(row, normalized_columns, "program_number")
            )
            number_of_horses = parse_optional_int(
                get_row_value(row, normalized_columns, "number_of_horses")
            )
            odds = parse_optional_float(
                get_row_value(row, normalized_columns, "odds")
            )
            prize = parse_optional_float(
                get_row_value(row, normalized_columns, "prize")
            )
            bracket_number = parse_optional_int(
                get_row_value(row, normalized_columns, "bracket_number")
            )
            horse_number = parse_optional_int(
                get_row_value(row, normalized_columns, "horse_number")
            )
            horse_weight = parse_optional_float(
                get_row_value(row, normalized_columns, "horse_weight")
            )

            checklist_data = build_import_checklist_data(
                row,
                normalized_columns,
                criteria_items,
            )

            target_checklist_id = None

            if checklist_id is not None:
                target_checklist_id = get_checklist_by_id(
                    checklist_id,
                    owner_id,
                )

            if target_checklist_id is None:
                target_checklist_id = find_checklist_id_by_horse_and_date(
                    owner_id,
                    horse_id,
                    race_date,
                )

            if target_checklist_id is not None:
                success, message = update_checklist(
                    checklist_id=target_checklist_id,
                    owner_id=owner_id,
                    horse_id=horse_id,
                    horse_owner_id=horse_owner_id,
                    jockey_id=jockey_id,
                    previous_jockey_id=previous_jockey_id,
                    trainer_id=trainer_id,
                    breeding_farm_id=breeding_farm_id,
                    stallion_id=stallion_id,
                    broodmare_sire_id=broodmare_sire_id,
                    venue_id=venue_id,
                    previous_venue_id=previous_venue_id,
                    race_name_id=race_name_id,
                    distance=distance,
                    previous_distance=previous_distance,
                    date_of_race=race_date,
                    previous_race_date=previous_race_date,
                    weight_change=weight_change,
                    memo=memo,
                    finished_place=finished_place,
                    program_number=program_number,
                    number_of_horses=number_of_horses,
                    odds=odds,
                    prize=prize,
                    checklist_data=checklist_data,
                    bracket_number=bracket_number,
                    horse_number=horse_number,
                    horse_weight=horse_weight,
                )

                if success:
                    updated_count += 1
                else:
                    failed_rows.append((row_number, message))

            else:
                success, message = add_checklist(
                    owner_id=owner_id,
                    horse_id=horse_id,
                    horse_owner_id=horse_owner_id,
                    jockey_id=jockey_id,
                    previous_jockey_id=previous_jockey_id,
                    trainer_id=trainer_id,
                    breeding_farm_id=breeding_farm_id,
                    stallion_id=stallion_id,
                    broodmare_sire_id=broodmare_sire_id,
                    venue_id=venue_id,
                    previous_venue_id=previous_venue_id,
                    race_name_id=race_name_id,
                    distance=distance,
                    previous_distance=previous_distance,
                    date_of_race=race_date,
                    previous_race_date=previous_race_date,
                    weight_change=weight_change,
                    memo=memo,
                    finished_place=finished_place,
                    checklist_data=checklist_data,
                    program_number=program_number,
                    number_of_horses=number_of_horses,
                    odds=odds,
                    prize=prize,
                    bracket_number=bracket_number,
                    horse_number=horse_number,
                    horse_weight=horse_weight,
                )

                if success:
                    added_count += 1
                else:
                    failed_rows.append((row_number, message))

        except Exception as error:
            failed_rows.append((row_number, str(error)))

    return added_count, updated_count, len(failed_rows), failed_rows


# -------------------------------------------------
# UI helpers
# -------------------------------------------------
def render_template_page(template_type, title, input_label):
    owner_id = st.session_state.user_id
    _, name_column = TEMPLATE_CONFIG[template_type]

    st.header(title)

    with st.form(f"add_{template_type}_form", clear_on_submit=True):
        new_value = st.text_input(input_label)
        _bd_template_add_birthday_field(template_type, owner_id)
        _br_template_add_field(template_type, owner_id)
        submitted = st.form_submit_button("Add")

        if submitted:
            success, message = _bd_template_add(_br_template_add(add_template_item), 
                template_type,
                owner_id,
                new_value,
            )
            if success:
                st.success(message)
                st.rerun()
            else:
                st.error(message)

    st.subheader("Edit or delete registered items")

    items = get_template_items(template_type, owner_id)

    if not items:
        st.info("No items registered yet.")
        return

    for item in items:
        item_id = item["id"]
        item_name = item[name_column]

        with st.expander(item_name):
            edit_value = st.text_input(
                "Name",
                value=item_name,
                key=f"{template_type}_edit_name_{item_id}",
            )
            _bd_template_birthday_field(template_type, owner_id, item['id'])
            _br_template_edit_field(template_type, owner_id, item['id'])

            col1, col2 = st.columns(2)

            with col1:
                if st.button(
                    "Update",
                    key=f"{template_type}_update_{item_id}",
                ):
                    success, message = _bd_template_update(_br_template_update(update_template_item), 
                        template_type,
                        item_id,
                        owner_id,
                        edit_value,
                    )
                    if success:
                        st.success(message)
                        st.rerun()
                    else:
                        st.error(message)

            with col2:
                if st.button(
                    "Delete",
                    key=f"{template_type}_delete_{item_id}",
                ):
                    success, message = delete_template_item(
                        template_type,
                        item_id,
                        owner_id,
                    )
                    if success:
                        st.success(message)
                        st.rerun()
                    else:
                        st.error(message)


# RACE_CHECKLIST_ACCEPT_NEW_REFERENCE_NAMES_V1
def render_race_reference_input(label, existing_options, key):
    import inspect
    names = [clean_text(value) for value in existing_options[1:] if clean_text(value)]
    try:
        supports_new_options = 'accept_new_options' in inspect.signature(st.selectbox).parameters
    except (TypeError, ValueError):
        supports_new_options = False
    if supports_new_options:
        selected_name = st.selectbox(label, options=names, index=None, key=key, accept_new_options=True, placeholder='Select a registered name or type a new name', help='Registered names remain available as suggestions. A new name is registered when you save the checklist.')
        return clean_text(selected_name)
    selected_name = st.selectbox(label, options=[None] + names, index=None if key in st.session_state else 0, format_func=lambda value: value if value is not None else '(No selection)', key=key)
    new_name = st.text_input(f'New name for {label}', key=f'{key}_new_name', help='Optional. Enter a name that is not listed above. If entered, this name takes priority over the selected name.')
    return clean_text(new_name) or clean_text(selected_name)



def resolve_race_reference_input(template_type, owner_id, value):
    name = clean_text(value)

    if not name:
        return None

    item_id = find_or_create_template_item(
        template_type,
        owner_id,
        name,
    )

    if item_id is None:
        raise ValueError(
            f"Could not register or find {template_type.replace('_', ' ')}: "
            f"{name}. Please try again."
        )

    return item_id

# RACE_CHECKLIST_PREVIOUS_RECORD_V1

def _plr_latest_record(owner_id, horse_name, race_date):
    from contextlib import closing
    from datetime import datetime

    horse_id = find_template_item_id("horse", owner_id, horse_name)
    if horse_id is None or race_date is None:
        return None

    with closing(get_db_connection()) as conn:
        rows = conn.execute(
            "SELECT c.id, c.date_of_race, c.distance, "
            "jockeys.jockey_name AS jockey_name, "
            "venues.venue_name AS venue_name "
            "FROM checklists c "
            "LEFT JOIN jockeys ON jockeys.id = c.jockey_id "
            "AND jockeys.owner_id = c.owner_id "
            "LEFT JOIN venues ON venues.id = c.venue_id "
            "AND venues.owner_id = c.owner_id "
            "WHERE c.owner_id = ? AND c.horse_id = ?",
            (owner_id, horse_id),
        ).fetchall()

    latest = None
    for row in rows:
        day = parse_race_date(row["date_of_race"])
        if isinstance(day, datetime):
            day = day.date()
        if day is None or day >= race_date:
            continue
        rank = (day, row["id"])
        if latest is None or rank > latest[0]:
            latest = (rank, row, day)

    if latest is None:
        return None

    _, row, day = latest
    distance = row["distance"]
    try:
        distance = int(distance) if distance is not None else None
    except (TypeError, ValueError, OverflowError):
        distance = None

    return {
        "id": row["id"],
        "date": day,
        "distance": distance,
        "jockey": clean_text(row["jockey_name"]),
        "venue": clean_text(row["venue_name"]),
    }


def _plr_apply(owner_id, horse_name, keys, state_key):
    from datetime import date

    race_date = st.session_state.get(keys["race_date"], date.today())
    record = _plr_latest_record(owner_id, horse_name, race_date)

    if record is None:
        st.session_state[state_key + "_message"] = (
            "No earlier record is available for this horse "
            "and race date."
        )
        return

    loaded = []

    for field, label in (("jockey", "previous jockey"), ("venue", "previous venue")):
        value = record[field]
        if value:
            st.session_state[keys[field]] = value
            new_name_key = keys[field] + "_new_name"
            if new_name_key in st.session_state:
                st.session_state[new_name_key] = ""
            loaded.append(label)

    if record["distance"] is not None and 1 <= record["distance"] <= 5000:
        st.session_state[keys["distance"]] = record["distance"]
        loaded.append("previous distance")

    if date(1980, 1, 1) <= record["date"] <= date(2100, 12, 31):
        st.session_state[keys["date"]] = record["date"]
        loaded.append("previous race date")

    st.session_state[state_key] = "applied"
    st.session_state[state_key + "_message"] = (
        "Loaded from the horse's latest earlier record ("
        + record["date"].isoformat()
        + "): "
        + ", ".join(loaded)
        + ". Missing source values were left unchanged."
    )


def _plr_decline(state_key):
    st.session_state[state_key] = "declined"


def _plr_previous_record_prompt(owner_id, horse_name, keys):
    from datetime import date

    horse_name = clean_text(horse_name)
    if not horse_name:
        return

    race_date = st.session_state.get(keys["race_date"], date.today())
    record = _plr_latest_record(owner_id, horse_name, race_date)
    if record is None:
        return

    state_key = f"plr_{keys['date']}_{horse_name.casefold()}"
    choice = st.session_state.get(state_key)
    message = st.session_state.pop(state_key + "_message", None)

    if choice == "declined":
        return

    with st.container(border=True):
        if choice == "applied":
            st.success(message or "Previous race details were loaded.")
            return

        if message:
            st.warning(message)

        details = [record["date"].isoformat()]
        if record["jockey"]:
            details.append(f"Jockey: {record['jockey']}")
        if record["venue"]:
            details.append(f"Venue: {record['venue']}")
        if record["distance"] is not None:
            details.append(f"Distance: {record['distance']} m")

        st.write(
            f"**{horse_name}** has an earlier record. "
            "Use the latest one as this race's previous race?"
        )
        st.caption(" · ".join(details))

        yes_column, no_column = st.columns(2)
        with yes_column:
            st.button(
                "Use latest record",
                key=state_key + "_use",
                type="primary",
                width="stretch",
                on_click=_plr_apply,
                args=(owner_id, horse_name, keys, state_key),
            )
        with no_column:
            st.button(
                "Not now",
                key=state_key + "_decline",
                width="stretch",
                on_click=_plr_decline,
                args=(state_key,),
            )

def render_race_checklist_page():
    owner_id = st.session_state.user_id
    st.header('Race Checklist')
    revision_key = f'race_registration_{owner_id}_revision'
    message_key = f'race_registration_{owner_id}_message'
    revision = st.session_state.get(revision_key, 0)

    def registration_key(field_name):
        return f'race_registration_{owner_id}_{revision}_{field_name}'
    saved_message = st.session_state.pop(message_key, None)
    if saved_message:
        st.success(saved_message)
    horses = get_user_horses(owner_id)
    horse_owners = get_user_horse_owners(owner_id)
    jockeys = get_user_jockeys(owner_id)
    trainers = get_user_trainers(owner_id)
    breeding_farms = get_user_breeding_farms(owner_id)
    stallions = get_user_stallions(owner_id)
    venues = get_user_venues(owner_id)
    race_names = get_user_race_names(owner_id)
    criteria = get_user_criteria(owner_id)
    horse_options, horse_ids = make_options(horses, 'horse_name')
    horse_owner_options, horse_owner_ids = make_options(horse_owners, 'horse_owner_name')
    jockey_options, jockey_ids = make_options(jockeys, 'jockey_name')
    trainer_options, trainer_ids = make_options(trainers, 'trainer_name')
    breeding_farm_options, breeding_farm_ids = make_options(breeding_farms, 'breeding_farm_name')
    stallion_options, stallion_ids = make_options(stallions, 'stallion_name')
    venue_options, venue_ids = make_options(venues, 'venue_name')
    race_options, race_ids = make_options(race_names, 'race_name')
    _rf_loader(owner_id, 'registration', {'selected_race_idx': registration_key('selected_race_idx') + '_accept_name', 'distance': registration_key('distance'), 'date_of_race': registration_key('date_of_race'), 'program_number': registration_key('program_number'), 'number_of_horses': registration_key('number_of_horses'), 'race_class_id': registration_key('race_class_id'), 'selected_venue_idx': registration_key('selected_venue_idx') + '_accept_name'})
    _htc_checklist_loader(owner_id, {'horse': registration_key('selected_horse_idx') + '_accept_name', 'horse_owner': registration_key('selected_horse_owner_idx') + '_accept_name', 'breeding_farm': registration_key('selected_breeding_farm_idx') + '_accept_name', 'stallion': registration_key('selected_stallion_idx') + '_accept_name', 'broodmare_sire': registration_key('selected_broodmare_sire_idx') + '_accept_name', 'trainer': registration_key('selected_trainer_idx') + '_accept_name', 'breeding_region': registration_key('selected_breeding_region_idx') + '_accept_name'})
    with st.container():
        selected_horse_idx = _ht_horse_input('Select Horse (optional)', horse_options, key=registration_key('selected_horse_idx') + '_accept_name', target_keys={'horse_owner': registration_key('selected_horse_owner_idx') + '_accept_name', 'trainer': registration_key('selected_trainer_idx') + '_accept_name', 'stallion': registration_key('selected_stallion_idx') + '_accept_name', 'broodmare_sire': registration_key('selected_broodmare_sire_idx') + '_accept_name', 'breeding_farm': registration_key('selected_breeding_farm_idx') + '_accept_name', 'breeding_region': registration_key('selected_breeding_region_idx') + '_accept_name'})
        _plr_previous_record_prompt(owner_id, selected_horse_idx, {'jockey': registration_key('selected_previous_jockey_idx') + '_accept_name', 'venue': registration_key('selected_previous_venue_idx') + '_accept_name', 'distance': registration_key('previous_distance'), 'date': registration_key('previous_race_date'), 'race_date': registration_key('date_of_race')})
        selected_horse_owner_idx = _ht_reference_input('Select Horse Owner (optional)', horse_owner_options, key=registration_key('selected_horse_owner_idx') + '_accept_name')
        selected_jockey_idx = render_race_reference_input('Select Jockey (optional)', jockey_options, key=registration_key('selected_jockey_idx') + '_accept_name')
        selected_previous_jockey_idx = render_race_reference_input('Select Previous Jockey (optional)', jockey_options, key=registration_key('selected_previous_jockey_idx') + '_accept_name')
        selected_trainer_idx = _ht_reference_input('Select Trainer (optional)', trainer_options, key=registration_key('selected_trainer_idx') + '_accept_name')
        selected_breeding_farm_idx = _ht_reference_input('Select Breeding Farm (optional)', breeding_farm_options, key=registration_key('selected_breeding_farm_idx') + '_accept_name')
        selected_breeding_region_idx = _br_registration_input(owner_id, selected_horse_idx, registration_key('selected_breeding_region_idx') + '_accept_name')
        selected_stallion_idx = _ht_reference_input('Select Stallion (optional)', stallion_options, key=registration_key('selected_stallion_idx') + '_accept_name')
        selected_broodmare_sire_idx = _ht_reference_input('Select Broodmare Sire (optional)', stallion_options, key=registration_key('selected_broodmare_sire_idx') + '_accept_name')
        selected_venue_idx = render_race_reference_input('Select Venue (optional)', venue_options, key=registration_key('selected_venue_idx') + '_accept_name')
        selected_previous_venue_idx = render_race_reference_input('Select Previous Venue (optional)', venue_options, key=registration_key('selected_previous_venue_idx') + '_accept_name')
        selected_race_idx = render_race_reference_input('Select Race Name (optional)', race_options, key=registration_key('selected_race_idx') + '_accept_name')
        rf_registration_class_id = _rf_class_select(owner_id, registration_key('race_class_id'))
        distance = _rf_seeded_widget(st.number_input, 'Distance (meters)', min_value=0, max_value=5000, value=0, step=100, key=registration_key('distance'))
        previous_distance = _rf_seeded_widget(st.number_input, 'Previous Distance (meters) (optional)', min_value=0, max_value=5000, value=0, step=100, key=registration_key('previous_distance'))
        date_of_race = _rf_seeded_widget(st.date_input, 'Date of Race', min_value=date(1980, 1, 1), max_value=date(2100, 12, 31), value=date.today(), key=registration_key('date_of_race'))
        previous_race_date = st.date_input('Previous Race Date (optional)', min_value=date(1980, 1, 1), max_value=date(2100, 12, 31), value=None, key=registration_key('previous_race_date'))
        _bd_race_birthday_input(owner_id, selected_horse_idx, date_of_race, registration_key('horse_birthday'))
        interval_days_preview = calculate_interval_days(date_of_race, previous_race_date)
        if date_of_race is None:
            st.warning('Please enter the date of race.')
        elif previous_race_date is not None and previous_race_date > date_of_race:
            st.warning('Previous race date cannot be after the current race date.')
        elif interval_days_preview is None:
            st.caption('Days Since Last Race: Enter a previous race date to calculate.')
        else:
            st.info(f'Days Since Last Race: {interval_days_preview} day(s)')
        weight_change = st.number_input('Weight Change (kg) (optional)', min_value=-999.9, max_value=999.9, value=0.0, step=0.1, help='Enter a negative value for weight loss. For weight gain, enter the number without a + sign. 0 is saved as 0 when this field is used.', key=registration_key('weight_change'), on_change=_pw_link, args=(registration_key('horse_weight'), registration_key('previous_horse_weight'), registration_key('weight_change'), 'change'))
        memo = st.text_area('Memo (optional)', key=registration_key('memo'))
        finished_place = st.text_input('Finished Place (optional)', key=registration_key('finished_place'))
        col1, col2 = st.columns(2)
        with col1:
            program_number = _rf_seeded_widget(st.number_input, 'Program Number (optional) (レース番号)', min_value=0, max_value=12, value=0, key=registration_key('program_number'))
            number_of_horses = _rf_seeded_widget(st.number_input, 'Number of Horses (optional) (出走頭数)', min_value=0, max_value=18, value=0, key=registration_key('number_of_horses'))
            odds = st.number_input('Odds (optional)', min_value=0.0, max_value=999.9, value=0.0, step=0.1, key=registration_key('odds'))
            prize = st.number_input('Prize (optional) (¥)', min_value=0.0, max_value=1000000000.0, value=0.0, step=1000.0, key=registration_key('prize'))
        with col2:
            bracket_number = st.number_input('Bracket Number (optional) (枠番)', min_value=0, max_value=8, value=0, key=registration_key('bracket_number'))
            horse_number = st.number_input('Horse Number (optional) (馬番)', min_value=0, max_value=18, value=0, key=registration_key('horse_number'))
            horse_weight = st.number_input('Horse Weight (optional) (馬体重 kg)', min_value=0.0, max_value=999.9, value=0.0, step=0.1, key=registration_key('horse_weight'), on_change=_pw_link, args=(registration_key('horse_weight'), registration_key('previous_horse_weight'), registration_key('weight_change'), 'weight'))
            previous_horse_weight = _pw_race_previous_input(registration_key)
        st.write('Check the criteria that apply for this race (optional):')
        checklist_data = {}
        for criterion in criteria:
            criterion_name = criterion['criteria_name']
            checklist_data[criterion_name] = st.checkbox(criterion_name, key=registration_key(f"criterion_{criterion['id']}"))
        save_clicked = st.button('Save Checklist', key=registration_key('save_clicked'))
    if save_clicked:
        normalized_date_of_race = normalize_date(date_of_race)
        normalized_previous_race_date = normalize_date(previous_race_date)
        if normalized_previous_race_date and calculate_interval_days(normalized_date_of_race, normalized_previous_race_date) is None:
            st.error('Previous race date cannot be after the current race date.')
        else:
            if not normalized_date_of_race:
                st.error('Date of race is required.')
                return
            try:
                success, message = _bd_add_checklist(_br_wrap_add(add_checklist, selected_breeding_region_idx), owner_id=owner_id, horse_id=resolve_race_reference_input('horse', owner_id, selected_horse_idx), horse_owner_id=resolve_race_reference_input('horse_owner', owner_id, selected_horse_owner_idx), jockey_id=resolve_race_reference_input('jockey', owner_id, selected_jockey_idx), previous_jockey_id=resolve_race_reference_input('jockey', owner_id, selected_previous_jockey_idx), trainer_id=resolve_race_reference_input('trainer', owner_id, selected_trainer_idx), breeding_farm_id=resolve_race_reference_input('breeding_farm', owner_id, selected_breeding_farm_idx), stallion_id=resolve_race_reference_input('stallion', owner_id, selected_stallion_idx), broodmare_sire_id=resolve_race_reference_input('stallion', owner_id, selected_broodmare_sire_idx), venue_id=resolve_race_reference_input('venue', owner_id, selected_venue_idx), previous_venue_id=resolve_race_reference_input('venue', owner_id, selected_previous_venue_idx), race_name_id=resolve_race_reference_input('race_name', owner_id, selected_race_idx), distance=to_optional_int(distance), previous_distance=to_optional_int(previous_distance), date_of_race=normalized_date_of_race, previous_race_date=normalized_previous_race_date, weight_change=to_optional_signed_float(weight_change), memo=clean_text(memo), finished_place=clean_text(finished_place), checklist_data=checklist_data if any(checklist_data.values()) else None, program_number=to_optional_int(program_number), number_of_horses=to_optional_int(number_of_horses), odds=to_optional_float(odds), prize=to_optional_float(prize), bracket_number=to_optional_int(bracket_number), horse_number=to_optional_int(horse_number), horse_weight=to_optional_float(horse_weight), race_class_id=rf_registration_class_id)
            except ValueError as reference_error:
                st.error(str(reference_error))
                return
            if success:
                st.session_state[message_key] = message
                st.session_state[revision_key] = revision + 1
                st.rerun()
            else:
                st.error(message)
    render_batch_import_section(owner_id, criteria)









def render_batch_import_section(owner_id, criteria_items):
    st.markdown("---")
    st.subheader("Batch Import Race Checklists (CSV or Excel)")

    st.caption(
        "Download the template or filtered-results CSV, edit it, and upload "
        "it here. Every current checklist criterion is included as a "
        "`criteria__...` column. Use 1 / TRUE / YES for checked criteria. "
        "The interval_days value is calculated automatically from "
        "date_of_race and previous_race_date. Weight change accepts "
        "negative values; enter positive values without a + sign."
    )

    st.download_button(
        label="📥 Download CSV Template",
        data=build_import_template_bytes(criteria_items),
        file_name="race_checklist_import_template.csv",
        mime="text/csv",
    )

    uploaded_file = st.file_uploader(
        (
            "Upload CSV or XLSX. Required columns: horse_name and "
            "date_of_race. Optional id updates the matching checklist. "
            "Without id, horse_name + date_of_race updates a matching record "
            "or creates a new checklist."
        ),
        type=["csv", "xlsx"],
        key="batch_checklist_file",
    )

    if uploaded_file is None:
        return

    if not st.button("Import uploaded file", key="import_uploaded_file_button"):
        return

    try:
        if uploaded_file.name.lower().endswith(".csv"):
            df = pd.read_csv(uploaded_file, dtype=object)
        else:
            df = pd.read_excel(uploaded_file, dtype=object)

        added_count, updated_count, failed_count, failed_rows = (
            import_checklist_dataframe(
                owner_id,
                df,
                criteria_items,
            )
        )

        st.success(
            f"Import completed. Added: {added_count}. "
            f"Updated: {updated_count}. Failed: {failed_count}."
        )

        if failed_rows:
            failed_text = "; ".join(
                f"Row {row_number}: {message}"
                for row_number, message in failed_rows[:30]
            )

            if len(failed_rows) > 30:
                failed_text += f"; and {len(failed_rows) - 30} more."

            st.warning("Some rows were not imported. " + failed_text)

    except Exception as error:
        st.error(f"Error reading file: {error}")


# -------------------------------------------------
# Filter functions
# -------------------------------------------------
# CURRENT_REVIEW_FILTER_DIAGNOSTICS_V1
def _current_review_filter_safe_value(value):
    import datetime
    import math

    if value is None or isinstance(value, (str, bool, int)):
        return value

    if isinstance(value, float):
        return value if math.isfinite(value) else str(value)

    if isinstance(value, (datetime.date, datetime.datetime)):
        return value.isoformat()

    if isinstance(value, (list, tuple, set, frozenset)):
        items = list(value)

        if isinstance(value, (set, frozenset)):
            items.sort(key=str)

        return [
            _current_review_filter_safe_value(item)
            for item in items
        ]

    if isinstance(value, dict):
        return {
            str(key): _current_review_filter_safe_value(item)
            for key, item in value.items()
        }

    return str(value)


def _current_review_filter_length(value):
    try:
        return len(value)
    except (TypeError, AttributeError):
        return None


def _current_review_filter_is_record_argument(name, value):
    normalized = name.lower()

    if normalized in {
        "checklists",
        "records",
        "entries",
        "rows",
        "data",
        "filtered_checklists",
        "first_filtered_checklists",
        "second_filtered_checklists",
    }:
        return True

    if "checklists" in normalized:
        return True

    if isinstance(value, (list, tuple)) and value:
        first = value[0]

        if isinstance(first, dict):
            return bool(
                {
                    "horse_id",
                    "horse_name",
                    "horse_weight",
                    "race_date",
                }.intersection(first)
            )

    return False


def _current_review_filter_trace(function):
    import functools
    import inspect

    signature = inspect.signature(function)

    @functools.wraps(function)
    def wrapped(*args, **kwargs):
        captures = st.session_state.get(
            "_current_review_filter_capture_stack",
            [],
        )

        if not captures:
            return function(*args, **kwargs)

        # Capture only actual function arguments, not an unrelated snapshot
        # of all Session State keys.
        bound = signature.bind(*args, **kwargs)
        bound.apply_defaults()

        supplied = {}
        source_counts = {}

        for name, value in bound.arguments.items():
            if _current_review_filter_is_record_argument(name, value):
                source_counts[name] = _current_review_filter_length(value)
                continue

            # User identity is not a filtering control to display here.
            if name in {"owner_id", "user_id"}:
                continue

            supplied[name] = _current_review_filter_safe_value(value)

        result = function(*args, **kwargs)

        captures[-1].append({
            "arguments": supplied,
            "source_counts": source_counts,
            "result_count": _current_review_filter_length(result),
        })

        return result

    return wrapped


def _current_review_filter_render(calls):
    import json
    with st.expander('Current Review Filters', expanded=False):
        st.caption('These are the actual arguments received by the checklist filtering function during this page render. Restored and default values are included.')
        if not calls:
            st.info('The filtering function has not run during this render. No current filter results were captured.')
            return
        for index, call in enumerate(calls, start=1):
            st.markdown(f'#### Filtering pass {index}')
            counts = call['source_counts']
            output_count = call['result_count']
            if counts:
                sources = '; '.join((f'{name}: ' + (f'{count:,}' if count is not None else 'count unavailable') for name, count in counts.items()))
                output_text = f'{output_count:,}' if output_count is not None else 'count unavailable'
                st.write(f'Input records — {sources}. Output records — {output_text}.')
                if len(counts) == 1:
                    input_count = next(iter(counts.values()))
                    if input_count is not None and output_count is not None and (output_count < input_count):
                        st.warning('This filtering pass reduced the number of records. Its supplied values are shown below.')
                    elif input_count is not None and output_count == input_count:
                        st.caption('This pass did not reduce the record count. Conditions may still be enabled.')
            else:
                st.write('Output records: ' + (f'{output_count:,}' if output_count is not None else 'count unavailable'))
            arguments = call['arguments']
            rows = [{'Filter argument': name, 'Value received': json.dumps(value, ensure_ascii=False, sort_keys=True, default=str)} for name, value in arguments.items()]
            if rows:
                st.table(rows)
            else:
                st.info('No separate filter arguments were supplied.')
        st.caption('Read enable/apply switches together with their associated values. A stored range is not necessarily applied when its switch is false. Null values, empty lists, and default bounds are shown rather than guessed to be active or inactive.')
        st.caption('These counts describe calls to filter_checklists, not the number of rows visible on the current pagination page. The input may already be restricted by database loading or earlier application logic.')



# CURRENT_FILTER_VISIBILITY_BELOW_HEADER_V1
def _current_review_filter_place_panel():
    stack = st.session_state.get(
        "_current_review_filter_capture_stack",
        [],
    )

    if stack:
        stack[-1].panel = st.container()


def _current_review_filter_page(function):
    import functools

    @functools.wraps(function)
    def wrapped(*args, **kwargs):
        class ReviewFilterCalls(list):
            pass

        calls = ReviewFilterCalls()
        calls.panel = None

        state_key = "_current_review_filter_capture_stack"
        stack = st.session_state.get(state_key)

        if stack is None:
            stack = []
            st.session_state[state_key] = stack

        stack.append(calls)

        try:
            return function(*args, **kwargs)
        finally:
            if stack and stack[-1] is calls:
                stack.pop()

            # The original review function reserves this container directly
            # after its header. Do not create a fallback above the header.
            if calls.panel is not None:
                with calls.panel:
                    _current_review_filter_render(calls)

    return wrapped


@_current_review_filter_trace
def filter_checklists(checklists, selected_filters, selected_venue_ids, criteria_filters, criteria_mode, distance_from, distance_to, previous_distance_from, previous_distance_to, interval_days_from, interval_days_to, weight_change_from, weight_change_to, date_from, date_to, memo_keyword, program_number, number_of_horses, finished_places, exclude_finished_places, odds_from, odds_to, prize_from, prize_to, enable_bracket_filter, bracket_from, bracket_to, enable_horse_filter, horse_from, horse_to, enable_weight_filter, weight_from, weight_to, enable_weight_change_filter=False, enable_distance_filter=False, enable_previous_distance_filter=False, enable_interval_days_filter=False):
    filtered = []
    for entry in checklists:
        matches = True
        for field_name, selected_id in selected_filters.items():
            if selected_id is not None and entry.get(field_name) != selected_id:
                matches = False
                break
        if not matches:
            continue
        if selected_venue_ids and entry.get('venue_id') not in selected_venue_ids:
            continue
        entry_date = parse_race_date(entry.get('date_of_race'))
        if date_from and (entry_date is None or entry_date < date_from):
            continue
        if date_to and (entry_date is None or entry_date > date_to):
            continue
        checklist_map = entry.get('checklist') or {}
        if criteria_filters:
            if criteria_mode == 'AND':
                if not all((checklist_map.get(item, False) for item in criteria_filters)):
                    continue
            elif criteria_mode == 'OR':
                if not any((checklist_map.get(item, False) for item in criteria_filters)):
                    continue
            elif criteria_mode == 'NOT matched by criteria':
                if any((checklist_map.get(item, False) for item in criteria_filters)):
                    continue
        if enable_distance_filter:
            distance_value = entry.get('distance')
            if distance_value is None:
                continue
            if distance_value < distance_from or distance_value > distance_to:
                continue
        if enable_previous_distance_filter:
            previous_distance_value = entry.get('previous_distance')
            if previous_distance_value is None:
                continue
            if previous_distance_value < previous_distance_from or previous_distance_value > previous_distance_to:
                continue
        if enable_interval_days_filter:
            interval_days_value = entry.get('interval_days')
            if interval_days_value is None:
                continue
            if interval_days_value < interval_days_from or interval_days_value > interval_days_to:
                continue
        if enable_weight_change_filter:
            weight_change_value = entry.get('weight_change')
            if weight_change_value is None:
                continue
            if weight_change_value < weight_change_from or weight_change_value > weight_change_to:
                continue
        if memo_keyword.strip():
            keyword = memo_keyword.strip().lower()
            searchable_text = ' | '.join([clean_text(entry.get('memo')).lower(), clean_text(entry.get('horse_name')).lower(), clean_text(entry.get('horse_owner_name')).lower(), clean_text(entry.get('jockey_name')).lower(), clean_text(entry.get('previous_jockey_name')).lower(), clean_text(entry.get('trainer_name')).lower(), clean_text(entry.get('breeding_farm_name')).lower(), clean_text(entry.get('stallion_name')).lower(), clean_text(entry.get('broodmare_sire_name')).lower(), clean_text(entry.get('venue_name')).lower(), clean_text(entry.get('previous_venue_name')).lower(), clean_text(entry.get('race_name')).lower()])
            if keyword not in searchable_text:
                continue
        if program_number > 0:
            if entry.get('program_number') != program_number:
                continue
        if number_of_horses > 0:
            if entry.get('number_of_horses') != number_of_horses:
                continue
        entry_finished_place = clean_text(entry.get('finished_place'))
        if finished_places and entry_finished_place not in finished_places:
            continue
        if exclude_finished_places and entry_finished_place in exclude_finished_places:
            continue
        odds_value = entry.get('odds')
        if odds_value is None:
            if odds_from > 0:
                continue
        elif odds_value < odds_from or odds_value > odds_to:
            continue
        prize_value = entry.get('prize')
        if prize_value is None:
            if prize_from > 0:
                continue
        elif prize_value < prize_from or prize_value > prize_to:
            continue
        if enable_bracket_filter:
            bracket_value = entry.get('bracket_number')
            if bracket_value is None:
                continue
            if bracket_value < bracket_from or bracket_value > bracket_to:
                continue
        if enable_horse_filter:
            horse_number_value = entry.get('horse_number')
            if horse_number_value is None:
                continue
            if horse_number_value < horse_from or horse_number_value > horse_to:
                continue
        if enable_weight_filter:
            horse_weight_value = entry.get('horse_weight')
            if horse_weight_value is None:
                continue
            if horse_weight_value < weight_from or horse_weight_value > weight_to:
                continue
        filtered.append(entry)
    return filtered



# REVIEW_ARROW_TYPES_AND_WIDTH_FIX_V1
def _review_arrow_safe_summary(dataframe):
    if dataframe.empty:
        return dataframe
    numeric_columns = {'ID', 'Days Since Last Race', 'Distance', 'Previous Distance', 'Weight Change (kg)', 'Horse Weight (kg)', 'Odds', 'Program Number', 'Number of Horses', 'Bracket Number', 'Horse Number', 'Prize (¥)'}
    for column in dataframe.columns:
        if column in numeric_columns:
            numeric = pd.to_numeric(dataframe[column], errors='coerce')
            numeric = numeric.mask(numeric.isin([float('inf'), float('-inf')]))
            if column == 'ID':
                valid = numeric.dropna()
                if valid.empty or (valid % 1 == 0).all():
                    dataframe[column] = numeric.astype('Int64')
                else:
                    dataframe[column] = numeric.astype('Float64')
            else:
                dataframe[column] = numeric.astype('Float64')
        else:
            dataframe[column] = dataframe[column].astype('string').fillna('')
    return dataframe


# REVIEW_TABLE_TALLER_AND_REFERENCE_COLUMNS_V1
# REVIEW_MATCHED_TABLE_MEMO_V1
def build_summary_dataframe(checklists):
    summary_rows = []
    for entry in checklists:
        checked_criteria = [key for key, value in (entry.get('checklist') or {}).items() if value]
        summary_rows.append({'ID': entry['id'], 'Date': entry.get('date_of_race') or '', 'Previous Race Date': entry.get('previous_race_date') or '', 'Days Since Last Race': entry.get('interval_days') if entry.get('interval_days') is not None else '', 'Bracket Number': entry.get('bracket_number'), 'Horse Number': entry.get('horse_number'), 'Horse': entry.get('horse_name') or '', 'Memo': '' if entry.get('memo') is None else str(entry.get('memo')), 'Horse Owner': entry.get('horse_owner_name') or '', 'Jockey': entry.get('jockey_name') or '', 'Trainer': entry.get('trainer_name') or '', 'Breeding Farm': entry.get('breeding_farm_name') or '', 'Breeding Region': entry.get('breeding_region_name') or '', 'Stallion': entry.get('stallion_name') or '', 'Race': entry.get('race_name') or '', 'Venue': entry.get('venue_name') or '', 'Previous Venue': entry.get('previous_venue_name') or '', 'Distance': entry.get('distance') or '', 'Previous Distance': entry.get('previous_distance') or '', 'Weight Change (kg)': format_signed_number(entry.get('weight_change')), 'Horse Weight (kg)': entry.get('horse_weight') or '', 'Place': entry.get('finished_place') or '', 'Odds': entry.get('odds') if entry.get('odds') is not None else '', 'Prize (¥)': _crp_number(entry.get('prize')), 'Criteria': ' | '.join(checked_criteria), 'Race Class': entry.get('race_class_name') or ''})
    return _review_arrow_safe_summary(pd.DataFrame(summary_rows))







def calculate_review_metrics(filtered_checklists):
    completed = [
        entry
        for entry in filtered_checklists
        if clean_text(entry.get("finished_place")).isdigit()
    ]

    first = [
        entry
        for entry in completed
        if int(clean_text(entry.get("finished_place"))) == 1
    ]

    within_3 = [
        entry
        for entry in completed
        if int(clean_text(entry.get("finished_place"))) in (1, 2, 3)
    ]

    odds_values = [
        entry["odds"]
        for entry in within_3
        if isinstance(entry.get("odds"), (int, float))
    ]

    prize_values = [
        entry["prize"]
        for entry in within_3
        if isinstance(entry.get("prize"), (int, float))
    ]

    horse_weight_values = [
        entry["horse_weight"]
        for entry in within_3
        if isinstance(entry.get("horse_weight"), (int, float))
    ]

    distance_values = [
        entry["distance"]
        for entry in within_3
        if isinstance(entry.get("distance"), (int, float))
    ]

    interval_days_values = [
        entry["interval_days"]
        for entry in within_3
        if isinstance(entry.get("interval_days"), (int, float))
    ]

    return {
        "total": len(filtered_checklists),
        "completed": len(completed),
        "win_rate": (
            len(first) / len(completed) * 100
            if completed
            else None
        ),
        "top_3_rate": (
            len(within_3) / len(completed) * 100
            if completed
            else None
        ),
        "average_top_3_odds": (
            sum(odds_values) / len(odds_values)
            if odds_values
            else None
        ),
        "average_top_3_prize": (
            sum(prize_values) / len(prize_values)
            if prize_values
            else None
        ),
        "average_top_3_distance": (
            sum(distance_values) / len(distance_values)
            if distance_values
            else None
        ),
        "average_top_3_interval_days": (
            sum(interval_days_values) / len(interval_days_values)
            if interval_days_values
            else None
        ),
        "average_top_3_weight": (
            sum(horse_weight_values) / len(horse_weight_values)
            if horse_weight_values
            else None
        ),
    }


# -------------------------------------------------
# Checklist editor
# -------------------------------------------------
# REVIEW_UPDATE_FILTER_AND_WEIGHT_PROTECTION_V1
def _review_filter_restore_key(owner_id):
    return f"review_pending_filter_restore_{owner_id}"


def _capture_review_update_filter_state(owner_id):
    from copy import deepcopy

    prefixes = (
        f"saved_filter_{owner_id}_",
        f"second_filter_{owner_id}_",
    )

    return {
        key: deepcopy(value)
        for key, value in st.session_state.items()
        if isinstance(key, str) and key.startswith(prefixes)
    }


# REVIEW_PROTECTED_WIDGET_STATE_FIX_V1
def _review_is_protected_filter_widget(key, owner_id):
    if not isinstance(key, str):
        return False

    # Explicitly covers the uploader identified in the reported error.
    protected_keys = {
        f"saved_filter_{owner_id}_backup_import_file",
        f"second_filter_{owner_id}_backup_import_file",
    }

    protected_keys.update([
        'batch_checklist_file',
        'import_uploaded_file_button',
        f'review_filter_history_clear_{owner_id}',
        f'review_filter_history_next_{owner_id}',
        f'review_filter_history_previous_{owner_id}',
        saved_filter_key(owner_id, 'backup_import_button'),
        saved_filter_key(owner_id, 'backup_import_file'),
        saved_filter_key(owner_id, 'delete_button'),
        saved_filter_key(owner_id, 'load_button'),
        saved_filter_key(owner_id, 'reset_button'),
        saved_filter_key(owner_id, 'save_button'),
        second_filter_key(owner_id, 'reset_button')
    ])

    return key in protected_keys

def _queue_review_update_filter_restore(owner_id, snapshot):
    from copy import deepcopy
    if not _review_is_protected_filter_widget(_review_filter_restore_key(owner_id), owner_id):
        st.session_state[_review_filter_restore_key(owner_id)] = deepcopy(snapshot)



def _restore_review_update_filter_state(owner_id):
    snapshot = st.session_state.pop(_review_filter_restore_key(owner_id), None)
    if not isinstance(snapshot, dict):
        return
    prefixes = (f'saved_filter_{owner_id}_', f'second_filter_{owner_id}_')
    for key, value in snapshot.items():
        if isinstance(key, str) and key.startswith(prefixes):
            if not _review_is_protected_filter_widget(key, owner_id):
                st.session_state[key] = value



def _review_editor_weight_value(
    entered_weight,
    existing_weight,
    clear_weight,
):
    if clear_weight:
        return None

    parsed_weight = to_optional_float(entered_weight)

    if parsed_weight is not None:
        return parsed_weight

    # Preserve the stored value rather than turning an empty editor value
    # into a destructive update.
    return existing_weight

def render_checklist_editor(entry, owner_id, horses, horse_owners, jockeys, trainers, breeding_farms, stallions, venues, race_names, criteria):
    _crf_require_native()
    _cru_prepare(owner_id, entry['id'], [_crf_key(owner_id, entry['id'], 'breeding_farm_id'), _crf_key(owner_id, entry['id'], 'broodmare_sire_id'), _crf_key(owner_id, entry['id'], 'horse_id'), _crf_key(owner_id, entry['id'], 'horse_owner_id'), _crf_key(owner_id, entry['id'], 'jockey_id'), _crf_key(owner_id, entry['id'], 'previous_jockey_id'), _crf_key(owner_id, entry['id'], 'previous_venue_id'), _crf_key(owner_id, entry['id'], 'race_class_id'), _crf_key(owner_id, entry['id'], 'race_name_id'), _crf_key(owner_id, entry['id'], 'stallion_id'), _crf_key(owner_id, entry['id'], 'trainer_id'), _crf_key(owner_id, entry['id'], 'venue_id')])
    st.subheader(f"Edit Checklist #{entry['id']}")
    horse_options, horse_ids = make_options(horses, 'horse_name')
    horse_owner_options, horse_owner_ids = make_options(horse_owners, 'horse_owner_name')
    jockey_options, jockey_ids = make_options(jockeys, 'jockey_name')
    trainer_options, trainer_ids = make_options(trainers, 'trainer_name')
    breeding_farm_options, breeding_farm_ids = make_options(breeding_farms, 'breeding_farm_name')
    stallion_options, stallion_ids = make_options(stallions, 'stallion_name')
    venue_options, venue_ids = make_options(venues, 'venue_name')
    race_options, race_ids = make_options(race_names, 'race_name')

    def selected_index(ids, entry_id):
        return ids.index(entry_id) if entry_id in ids else 0
    existing_date = parse_race_date(entry.get('date_of_race')) or date.today()
    existing_previous_race_date = parse_race_date(entry.get('previous_race_date'))
    _bd_editor_template_loaders(owner_id, entry)
    with st.form(f"edit_checklist_form_{entry['id']}"):
        edit_horse_idx, cru_new_horse_id = _crf_reference('Horse', owner_id, entry['id'], 'horse_id', horse_options, horse_ids, entry.get('horse_id'))
        edit_horse_owner_idx, cru_new_horse_owner_id = _crf_reference('Horse Owner', owner_id, entry['id'], 'horse_owner_id', horse_owner_options, horse_owner_ids, entry.get('horse_owner_id'))
        edit_jockey_idx, cru_new_jockey_id = _crf_reference('Jockey', owner_id, entry['id'], 'jockey_id', jockey_options, jockey_ids, entry.get('jockey_id'))
        edit_previous_jockey_idx, cru_new_previous_jockey_id = _crf_reference('Previous Jockey', owner_id, entry['id'], 'previous_jockey_id', jockey_options, jockey_ids, entry.get('previous_jockey_id'))
        edit_trainer_idx, cru_new_trainer_id = _crf_reference('Trainer', owner_id, entry['id'], 'trainer_id', trainer_options, trainer_ids, entry.get('trainer_id'))
        edit_breeding_farm_idx, cru_new_breeding_farm_id = _crf_reference('Breeding Farm', owner_id, entry['id'], 'breeding_farm_id', breeding_farm_options, breeding_farm_ids, entry.get('breeding_farm_id'))
        edit_breeding_region = _br_editor_input(owner_id, entry)
        edit_stallion_idx, cru_new_stallion_id = _crf_reference('Stallion', owner_id, entry['id'], 'stallion_id', stallion_options, stallion_ids, entry.get('stallion_id'))
        edit_broodmare_sire_idx, cru_new_broodmare_sire_id = _crf_reference('Broodmare Sire', owner_id, entry['id'], 'broodmare_sire_id', stallion_options, stallion_ids, entry.get('broodmare_sire_id'))
        edit_venue_idx, cru_new_venue_id = _crf_reference('Venue', owner_id, entry['id'], 'venue_id', venue_options, venue_ids, entry.get('venue_id'))
        edit_previous_venue_idx, cru_new_previous_venue_id = _crf_reference('Previous Venue', owner_id, entry['id'], 'previous_venue_id', venue_options, venue_ids, entry.get('previous_venue_id'))
        edit_race_idx, cru_new_race_name_id = _crf_reference('Race Name', owner_id, entry['id'], 'race_name_id', race_options, race_ids, entry.get('race_name_id'))
        rf_editor_class_id, cru_new_race_class_id = _crf_class(owner_id, entry)
        edit_distance = _rf_venue_editor_widget(st.number_input, 'Distance (meters)', min_value=0, max_value=5000, value=int(entry.get('distance') or 0), step=100, key=_rf_venue_editor_key(owner_id, entry['id'], 'edit_distance'))
        edit_previous_distance = st.number_input('Previous Distance (meters)', min_value=0, max_value=5000, value=int(entry.get('previous_distance') or 0), step=100)
        edit_date = _rf_venue_editor_widget(st.date_input, 'Date of Race', value=existing_date, key=_rf_venue_editor_key(owner_id, entry['id'], 'edit_date'))
        edit_previous_race_date = st.date_input('Previous Race Date (optional)', min_value=date(1980, 1, 1), max_value=edit_date, value=existing_previous_race_date)
        edit_interval_days_preview = calculate_interval_days(edit_date, edit_previous_race_date)
        if edit_interval_days_preview is None:
            st.caption('Days Since Last Race: Enter a previous race date to calculate.')
        else:
            st.info(f'Days Since Last Race: {edit_interval_days_preview} day(s)')
        edit_birthday = _bd_editor_birthday_input(owner_id, entry, edit_date)
        edit_weight_change = st.number_input('Weight Change (kg) (optional)', min_value=-999.9, max_value=999.9, value=float(entry.get('weight_change') or 0.0), step=0.1, help='Enter a negative value for weight loss. For weight gain, enter the number without a + sign.', key=_pw_editor_keys(owner_id, entry['id'])['change'])
        edit_memo = st.text_area('Memo', value=entry.get('memo') or '')
        edit_finished_place = st.text_input('Finished Place', value=entry.get('finished_place') or '')
        col1, col2 = st.columns(2)
        with col1:
            edit_program_number = _rf_venue_editor_widget(st.number_input, 'Program Number (レース番号)', min_value=0, max_value=12, value=int(entry.get('program_number') or 0), key=_rf_venue_editor_key(owner_id, entry['id'], 'edit_program_number'))
            edit_number_of_horses = _rf_venue_editor_widget(st.number_input, 'Number of Horses (出走頭数)', min_value=0, max_value=18, value=int(entry.get('number_of_horses') or 0), key=_rf_venue_editor_key(owner_id, entry['id'], 'edit_number_of_horses'))
            edit_odds = st.number_input('Odds', min_value=0.0, max_value=999.9, value=float(entry.get('odds') or 0.0), step=0.1)
            edit_prize = st.number_input('Prize (¥)', min_value=0.0, max_value=1000000000.0, value=float(entry.get('prize') or 0.0), step=1000.0)
        with col2:
            edit_bracket_number = st.number_input('Bracket Number (枠番)', min_value=0, max_value=8, value=int(entry.get('bracket_number') or 0))
            edit_horse_number = st.number_input('Horse Number (馬番)', min_value=0, max_value=18, value=int(entry.get('horse_number') or 0))
            edit_horse_weight = st.number_input('Horse Weight (kg)', min_value=0.0, max_value=999.9, value=float(entry.get('horse_weight') or 0.0), step=0.1, key=_pw_editor_keys(owner_id, entry['id'])['weight'])
            edit_previous_weight = _pw_editor_previous_input(owner_id, entry)
            clear_stored_horse_weight = st.checkbox('Clear stored horse weight', value=False, key=f"review_clear_horse_weight_{owner_id}_{entry['id']}", help='Leave unchecked to preserve the stored weight when the weight input is empty or zero.')
        st.write('Checklist criteria:')
        edit_checklist_data = {}
        existing_checklist_data = entry.get('checklist') or {}
        for criterion in criteria:
            criterion_name = criterion['criteria_name']
            edit_checklist_data[criterion_name] = st.checkbox(criterion_name, value=bool(existing_checklist_data.get(criterion_name, False)))
        update_clicked = st.form_submit_button('Update Checklist')
    delete_clicked = st.button('Delete This Checklist', key=f"delete_checklist_{entry['id']}", type='secondary')
    if update_clicked:
        normalized_edit_date = normalize_date(edit_date)
        normalized_edit_previous_race_date = normalize_date(edit_previous_race_date)
        if normalized_edit_previous_race_date and calculate_interval_days(normalized_edit_date, normalized_edit_previous_race_date) is None:
            st.error('Previous race date cannot be after the current race date.')
            return
        if edit_birthday is not None and edit_birthday > edit_date:
            st.error('Horse birthday cannot be after the race date.')
            return
        edit_previous_weight, edit_weight_change = _pw_resolve(edit_horse_weight, edit_previous_weight, edit_weight_change)
        _review_update_filter_snapshot = _capture_review_update_filter_state(owner_id)
        success, message = update_checklist(checklist_id=entry['id'], owner_id=owner_id, horse_id=get_selected_id(horse_ids, edit_horse_idx), horse_owner_id=get_selected_id(horse_owner_ids, edit_horse_owner_idx), jockey_id=get_selected_id(jockey_ids, edit_jockey_idx), previous_jockey_id=get_selected_id(jockey_ids, edit_previous_jockey_idx), trainer_id=get_selected_id(trainer_ids, edit_trainer_idx), breeding_farm_id=get_selected_id(breeding_farm_ids, edit_breeding_farm_idx), stallion_id=get_selected_id(stallion_ids, edit_stallion_idx), broodmare_sire_id=get_selected_id(stallion_ids, edit_broodmare_sire_idx), venue_id=get_selected_id(venue_ids, edit_venue_idx), previous_venue_id=get_selected_id(venue_ids, edit_previous_venue_idx), race_name_id=get_selected_id(race_ids, edit_race_idx), distance=to_optional_int(edit_distance), previous_distance=to_optional_int(edit_previous_distance), date_of_race=normalized_edit_date, previous_race_date=normalized_edit_previous_race_date, weight_change=to_optional_signed_float(edit_weight_change), memo=clean_text(edit_memo), finished_place=clean_text(edit_finished_place), program_number=to_optional_int(edit_program_number), number_of_horses=to_optional_int(edit_number_of_horses), odds=to_optional_float(edit_odds), prize=to_optional_float(edit_prize), checklist_data=edit_checklist_data if any(edit_checklist_data.values()) else None, bracket_number=to_optional_int(edit_bracket_number), horse_number=to_optional_int(edit_horse_number), horse_weight=_review_editor_weight_value(edit_horse_weight, entry.get('horse_weight'), clear_stored_horse_weight), race_class_id=rf_editor_class_id, _review_new_references={'horse_id': cru_new_horse_id, 'horse_owner_id': cru_new_horse_owner_id, 'jockey_id': cru_new_jockey_id, 'previous_jockey_id': cru_new_previous_jockey_id, 'trainer_id': cru_new_trainer_id, 'breeding_farm_id': cru_new_breeding_farm_id, 'stallion_id': cru_new_stallion_id, 'broodmare_sire_id': cru_new_broodmare_sire_id, 'venue_id': cru_new_venue_id, 'previous_venue_id': cru_new_previous_venue_id, 'race_name_id': cru_new_race_name_id, 'race_class_id': cru_new_race_class_id})
        if success:
            _pw_save(owner_id, entry['id'], edit_previous_weight)
            _bd_editor_save_birthday(owner_id, entry['id'], edit_birthday)
            _br_editor_save(owner_id, entry['id'], edit_breeding_region)
            st.success(message)
            _queue_review_update_filter_restore(owner_id, _review_update_filter_snapshot)
            _cru_mark_clear(owner_id, entry['id'])
            st.rerun()
        else:
            st.error(message)
    if delete_clicked:
        success, message = delete_checklist(entry['id'], owner_id)
        if success:
            st.success(message)
            st.session_state.pop('selected_review_checklist_id', None)
            st.rerun()
        else:
            st.error(message)







# -------------------------------------------------
# Second Filter UI
# -------------------------------------------------
# REVIEW_STABLE_NUMERIC_FILTER_VALUES_V1
def _review_numeric_filter_cache(owner_id):
    key = f"review_numeric_filter_cache_v1_{owner_id}"

    cache = st.session_state.get(key)

    if not isinstance(cache, dict):
        cache = {}
        st.session_state[key] = cache

    return cache


def _review_numeric_filter_identity(owner_id, widget_key):
    if not isinstance(widget_key, str):
        return None

    for prefix in (
        f"saved_filter_{owner_id}_",
        f"second_filter_{owner_id}_",
    ):
        if widget_key.startswith(prefix):
            return prefix, widget_key[len(prefix):]

    return None


def _review_repair_collapsed_numeric_filters(owner_id):
    defaults = get_filter_defaults()
    cache = _review_numeric_filter_cache(owner_id)

    collapsed_minimums = {
        "distance_to": 0,
        "previous_distance_to": 0,
        "interval_days_to": 0,
        "weight_change_to": -999.9,
        "odds_to": 0.0,
        "prize_to": 0.0,
        "bracket_to": 1,
        "horse_to": 1,
        "weight_to": 0.0,
    }

    optional_switches = (
        "enable_distance_filter",
        "enable_previous_distance_filter",
        "enable_interval_days_filter",
        "enable_weight_change_filter",
        "enable_bracket_filter",
        "enable_horse_filter",
        "enable_weight_filter",
    )

    repaired = []

    for prefix, title in (
        (f"saved_filter_{owner_id}_", "First Filter"),
        (f"second_filter_{owner_id}_", "Second Filter"),
    ):
        # Do not reinterpret a set of enabled optional numeric filters.
        if any(
            bool(st.session_state.get(prefix + field, False))
            for field in optional_switches
        ):
            continue

        collapsed = [
            field
            for field, minimum in collapsed_minimums.items()
            if (
                field in defaults
                and prefix + field in st.session_state
                and st.session_state[prefix + field] == minimum
                and defaults[field] != minimum
            )
        ]

        # This targets the multi-field failure in the supplied diagnostic,
        # rather than treating any legitimate zero upper bound as a bug.
        if len(collapsed) < 7:
            continue

        for field in collapsed:
            key = prefix + field
            value = defaults[field]

            st.session_state[key] = value
            cache[key] = value

        repaired.append(
            title + ": " + ", ".join(collapsed)
        )

    if repaired:
        st.session_state[
            f"review_numeric_filter_repair_notice_{owner_id}"
        ] = repaired


def _review_show_numeric_filter_repair_notice(owner_id):
    repaired = st.session_state.pop(
        f"review_numeric_filter_repair_notice_{owner_id}",
        [],
    )

    if repaired:
        st.info(
            "Recovered numeric filter upper bounds that had all fallen "
            "back to their minimum values. Other filter choices were "
            "preserved. Check Current Review Filters to confirm the ranges."
        )

        for message in repaired:
            st.caption(message)


def _review_stable_numeric_filter_input(
    widget_function,
    owner_id,
    *args,
    **kwargs,
):
    widget_key = kwargs.get("key")
    identity = _review_numeric_filter_identity(owner_id, widget_key)

    if identity is None:
        return widget_function(*args, **kwargs)

    _, field = identity
    defaults = get_filter_defaults()

    if field not in defaults:
        return widget_function(*args, **kwargs)

    default = defaults[field]

    # Leave nonnumeric fields and boolean switches to their own widgets.
    if isinstance(default, bool) or not isinstance(default, (int, float)):
        return widget_function(*args, **kwargs)

    cache = _review_numeric_filter_cache(owner_id)

    if widget_key not in st.session_state:
        # Recover a previously rendered value when a conditional widget's
        # own key has disappeared. Otherwise use the app's real default,
        # not the number input's minimum.
        value = cache.get(widget_key, default)

        if value is None:
            value = default

        st.session_state[widget_key] = value

    # Session State is the single source of the initial widget value.
    # Existing number inputs in this app use keyword arguments for value.
    kwargs["value"] = None

    result = widget_function(*args, **kwargs)

    # A filter number input is not intended to remain blank.
    # Keep a usable fallback in the independent cache without mutating
    # the widget's Session State after it has been instantiated.
    if result is not None:
        cache[widget_key] = result
        return result

    fallback = cache.get(widget_key, default)

    if fallback is None:
        fallback = default

    cache[widget_key] = fallback
    return fallback

def render_second_filter_section(owner_id, first_filtered_checklists, horse_ids, horse_options, horse_owner_ids, horse_owner_options, jockey_ids, jockey_options, trainer_ids, trainer_options, breeding_farm_ids, breeding_farm_options, stallion_ids, stallion_options, venue_ids, venue_options, race_ids, race_options, criteria):
    st.subheader('Second Filter')
    st.caption('The second filter calculates dominance within the first-filter results. It does not change the first-filter results list.')
    enable_second_filter = st.checkbox('Enable Second Filter', key=second_filter_key(owner_id, 'enabled'))
    if not enable_second_filter:
        return (None, False)
    clear_second_col1, clear_second_col2 = st.columns([3, 1])
    with clear_second_col1:
        st.caption('All conditions below are used only to calculate second-filter dominance within the first-filter results.')
    with clear_second_col2:
        if st.button('Clear Second Filter', key=second_filter_key(owner_id, 'reset_button'), type='secondary', width='stretch'):
            reset_second_filter_values(owner_id)
            st.session_state[second_filter_load_version_key(owner_id)] += 1
            st.rerun()
    left_col, right_col = st.columns(2)
    with left_col:
        selected_horse_id = render_second_filter_selectbox('Second Filter by Horse', owner_id, 'horse_id', horse_ids, horse_options)
        selected_horse_owner_id = render_second_filter_selectbox('Second Filter by Horse Owner', owner_id, 'horse_owner_id', horse_owner_ids, horse_owner_options)
        selected_jockey_id = render_second_filter_selectbox('Second Filter by Jockey', owner_id, 'jockey_id', jockey_ids, jockey_options)
        selected_previous_jockey_id = render_second_filter_selectbox('Second Filter by Previous Jockey', owner_id, 'previous_jockey_id', jockey_ids, jockey_options)
        selected_trainer_id = render_second_filter_selectbox('Second Filter by Trainer', owner_id, 'trainer_id', trainer_ids, trainer_options)
        selected_breeding_farm_id = render_second_filter_selectbox('Second Filter by Breeding Farm', owner_id, 'breeding_farm_id', breeding_farm_ids, breeding_farm_options)
        selected_stallion_id = render_second_filter_selectbox('Second Filter by Stallion', owner_id, 'stallion_id', stallion_ids, stallion_options)
        selected_broodmare_sire_id = render_second_filter_selectbox('Second Filter by Broodmare Sire', owner_id, 'broodmare_sire_id', stallion_ids, stallion_options)
        second_selected_venue_ids = st.multiselect('Second Filter by Venues', venue_ids[1:], format_func=lambda venue_id: venue_options[venue_ids.index(venue_id)], key=second_filter_key(owner_id, 'venue_ids'))
        selected_previous_venue_id = render_second_filter_selectbox('Second Filter by Previous Venue', owner_id, 'previous_venue_id', venue_ids, venue_options)
        selected_race_name_id = render_second_filter_selectbox('Second Filter by Race Name', owner_id, 'race_name_id', race_ids, race_options)
        rf_second_class_id = render_second_filter_selectbox('Second Filter by Race Class', owner_id, 'race_class_id', *_rf_class_options(owner_id))
        second_filter_memo_keyword = st.text_input('Second Filter memo or text contains keyword', key=second_filter_key(owner_id, 'memo_keyword'))
        second_filter_program_number = _review_stable_numeric_filter_input(st.number_input, owner_id, 'Second Filter by Program Number', min_value=0, max_value=12, step=1, help='0 = all', key=second_filter_key(owner_id, 'program_number'))
        second_filter_number_of_horses = _review_stable_numeric_filter_input(st.number_input, owner_id, 'Second Filter by Number of Horses', min_value=0, max_value=18, step=1, help='0 = all', key=second_filter_key(owner_id, 'number_of_horses'))
        second_filter_odds_from = _review_stable_numeric_filter_input(st.number_input, owner_id, 'Second Filter From Odds', min_value=0.0, max_value=999.9, step=0.1, key=second_filter_key(owner_id, 'odds_from'))
        second_filter_odds_to = _review_stable_numeric_filter_input(st.number_input, owner_id, 'Second Filter To Odds', min_value=0.0, max_value=999.9, step=0.1, key=second_filter_key(owner_id, 'odds_to'))
        _rs_range_slider(owner_id, 'Second Filter Odds range slider', second_filter_key(owner_id, 'odds_from'), second_filter_key(owner_id, 'odds_to'), 'odds')
        second_filter_prize_from = _review_stable_numeric_filter_input(st.number_input, owner_id, 'Second Filter From Prize (¥)', min_value=0.0, max_value=2000000000.0, step=1000.0, key=second_filter_key(owner_id, 'prize_from'))
        second_filter_prize_to = _review_stable_numeric_filter_input(st.number_input, owner_id, 'Second Filter To Prize (¥)', min_value=0.0, max_value=2000000000.0, step=1000.0, key=second_filter_key(owner_id, 'prize_to'))
        _rs_range_slider(owner_id, 'Second Filter Prize range slider (¥)', second_filter_key(owner_id, 'prize_from'), second_filter_key(owner_id, 'prize_to'), 'prize')
    with right_col:
        second_filter_criteria = st.multiselect('Second Filter by Criteria', [criterion['criteria_name'] for criterion in criteria], key=second_filter_key(owner_id, 'criteria'))
        second_criteria_mode = st.radio('Second Filter criteria match mode', ['AND', 'OR', 'NOT matched by criteria'], horizontal=True, key=second_filter_key(owner_id, 'criteria_mode'))
        with st.container(key='bd_side_second_distance'):
            _bd_side_by_side_css()
            _bd_columns_second_distance = st.columns(2)
            with _bd_columns_second_distance[0]:
                st.checkbox('Second Filter: Apply Distance Filter', key=second_filter_key(owner_id, 'enable_distance_filter'))
            with _bd_columns_second_distance[1]:
                _bd_exact_checkbox(owner_id, 'second_distance')
        second_filter_distance_from = _review_stable_numeric_filter_input(st.number_input, owner_id, 'Second Filter From Distance (meters)', min_value=0, max_value=5000, step=100, key=second_filter_key(owner_id, 'distance_from'), disabled=not st.session_state.get(second_filter_key(owner_id, 'enable_distance_filter'), False))
        second_filter_distance_to = _review_stable_numeric_filter_input(st.number_input, owner_id, 'Second Filter To Distance (meters)', min_value=0, max_value=5000, step=100, key=second_filter_key(owner_id, 'distance_to'), disabled=(not st.session_state.get(second_filter_key(owner_id, 'enable_distance_filter'), False)) or _bd_exact_checked(owner_id, 'second_distance'))
        second_filter_distance_to = _bd_exact_value(owner_id, 'second_distance', second_filter_distance_from, second_filter_distance_to)
        with st.container(key='bd_side_second_previous_distance'):
            _bd_side_by_side_css()
            _bd_columns_second_previous_distance = st.columns(2)
            with _bd_columns_second_previous_distance[0]:
                st.checkbox('Second Filter: Apply Previous Distance Filter', key=second_filter_key(owner_id, 'enable_previous_distance_filter'))
            with _bd_columns_second_previous_distance[1]:
                _bd_exact_checkbox(owner_id, 'second_previous_distance')
        second_filter_previous_distance_from = _review_stable_numeric_filter_input(st.number_input, owner_id, 'Second Filter From Previous Distance (meters)', min_value=0, max_value=5000, step=100, key=second_filter_key(owner_id, 'previous_distance_from'), disabled=not st.session_state.get(second_filter_key(owner_id, 'enable_previous_distance_filter'), False))
        second_filter_previous_distance_to = _review_stable_numeric_filter_input(st.number_input, owner_id, 'Second Filter To Previous Distance (meters)', min_value=0, max_value=5000, step=100, key=second_filter_key(owner_id, 'previous_distance_to'), disabled=(not st.session_state.get(second_filter_key(owner_id, 'enable_previous_distance_filter'), False)) or _bd_exact_checked(owner_id, 'second_previous_distance'))
        second_filter_previous_distance_to = _bd_exact_value(owner_id, 'second_previous_distance', second_filter_previous_distance_from, second_filter_previous_distance_to)
        st.checkbox('Second Filter: Apply Days Since Last Race Filter', key=second_filter_key(owner_id, 'enable_interval_days_filter'))
        second_filter_interval_days_from = _review_stable_numeric_filter_input(st.number_input, owner_id, 'Second Filter From Days Since Last Race', min_value=0, max_value=9999, step=1, key=second_filter_key(owner_id, 'interval_days_from'), disabled=not st.session_state.get(second_filter_key(owner_id, 'enable_interval_days_filter'), False))
        second_filter_interval_days_to = _review_stable_numeric_filter_input(st.number_input, owner_id, 'Second Filter To Days Since Last Race', min_value=0, max_value=9999, step=1, key=second_filter_key(owner_id, 'interval_days_to'), disabled=not st.session_state.get(second_filter_key(owner_id, 'enable_interval_days_filter'), False))
        _rs_range_slider(owner_id, 'Second Filter Days Since Last Race range slider', second_filter_key(owner_id, 'interval_days_from'), second_filter_key(owner_id, 'interval_days_to'), 'interval_days', disabled=not st.session_state.get(second_filter_key(owner_id, 'enable_interval_days_filter'), False))
        with st.container(key='bd_side_second_weight_change'):
            _bd_side_by_side_css()
            _bd_columns_second_weight_change = st.columns(2)
            with _bd_columns_second_weight_change[0]:
                second_filter_enable_weight_change_filter = st.checkbox('Apply Second Weight Change Filter', key=second_filter_key(owner_id, 'enable_weight_change_filter'), help='Check to apply the From/To weight-change range. Unchecked means weight change is ignored.')
            with _bd_columns_second_weight_change[1]:
                _bd_exact_checkbox(owner_id, 'second_weight_change')
        second_filter_weight_change_from = _review_stable_numeric_filter_input(st.number_input, owner_id, 'Second Filter From Weight Change (kg)', min_value=-999.9, max_value=999.9, step=0.1, key=second_filter_key(owner_id, 'weight_change_from'), disabled=not second_filter_enable_weight_change_filter)
        second_filter_weight_change_to = _review_stable_numeric_filter_input(st.number_input, owner_id, 'Second Filter To Weight Change (kg)', min_value=-999.9, max_value=999.9, step=0.1, key=second_filter_key(owner_id, 'weight_change_to'), disabled=(not second_filter_enable_weight_change_filter) or _bd_exact_checked(owner_id, 'second_weight_change'))
        second_filter_weight_change_to = _bd_exact_value(owner_id, 'second_weight_change', second_filter_weight_change_from, second_filter_weight_change_to)
        second_filter_date_from = st.date_input('Second Filter From Date', key=second_filter_key(owner_id, 'date_from'))
        second_filter_date_to = st.date_input('Second Filter To Date', key=second_filter_key(owner_id, 'date_to'))
        second_filter_places = st.multiselect('Second Filter by Finished Place (着順)', [str(i) for i in range(1, 19)], help='Example: Select 1, 2, 3 for top-three results.', key=second_filter_key(owner_id, 'places'))
        second_exclude_finished_places = st.multiselect('Second Filter Exclude Finished Place (着順)', [str(i) for i in range(1, 19)], help='Example: Select 1, 2, 3 to exclude first-, second-, and third-place results.', key=second_filter_key(owner_id, 'exclude_places'))
        with st.container(key='bd_side_second_bracket'):
            _bd_side_by_side_css()
            _bd_columns_second_bracket = st.columns(2)
            with _bd_columns_second_bracket[0]:
                second_enable_bracket_filter = st.checkbox('Enable Second Filter Bracket Number', key=second_filter_key(owner_id, 'enable_bracket_filter'))
            with _bd_columns_second_bracket[1]:
                _bd_exact_checkbox(owner_id, 'second_bracket')
        second_filter_bracket_from = _review_stable_numeric_filter_input(st.number_input, owner_id, 'Second Filter From Bracket Number (枠番)', min_value=1, max_value=8, step=1, key=second_filter_key(owner_id, 'bracket_from'))
        second_filter_bracket_to = _review_stable_numeric_filter_input(st.number_input, owner_id, 'Second Filter To Bracket Number (枠番)', min_value=1, max_value=8, step=1, key=second_filter_key(owner_id, 'bracket_to'), disabled=_bd_exact_checked(owner_id, 'second_bracket'))
        second_filter_bracket_to = _bd_exact_value(owner_id, 'second_bracket', second_filter_bracket_from, second_filter_bracket_to)
        with st.container(key='bd_side_second_horse'):
            _bd_side_by_side_css()
            _bd_columns_second_horse = st.columns(2)
            with _bd_columns_second_horse[0]:
                second_enable_horse_filter = st.checkbox('Enable Second Filter Horse Number', key=second_filter_key(owner_id, 'enable_horse_filter'))
            with _bd_columns_second_horse[1]:
                _bd_exact_checkbox(owner_id, 'second_horse')
        second_filter_horse_from = _review_stable_numeric_filter_input(st.number_input, owner_id, 'Second Filter From Horse Number (馬番)', min_value=1, max_value=18, step=1, key=second_filter_key(owner_id, 'horse_from'))
        second_filter_horse_to = _review_stable_numeric_filter_input(st.number_input, owner_id, 'Second Filter To Horse Number (馬番)', min_value=1, max_value=18, step=1, key=second_filter_key(owner_id, 'horse_to'), disabled=_bd_exact_checked(owner_id, 'second_horse'))
        second_filter_horse_to = _bd_exact_value(owner_id, 'second_horse', second_filter_horse_from, second_filter_horse_to)
        with st.container(key='bd_side_second_weight'):
            _bd_side_by_side_css()
            _bd_columns_second_weight = st.columns(2)
            with _bd_columns_second_weight[0]:
                second_enable_weight_filter = st.checkbox('Enable Second Filter Horse Weight', key=second_filter_key(owner_id, 'enable_weight_filter'))
            with _bd_columns_second_weight[1]:
                _bd_exact_checkbox(owner_id, 'second_weight')
        second_filter_weight_from = _review_stable_numeric_filter_input(st.number_input, owner_id, 'Second Filter From Horse Weight (kg)', min_value=0.0, max_value=999.9, step=0.1, key=second_filter_key(owner_id, 'weight_from'))
        second_filter_weight_to = _review_stable_numeric_filter_input(st.number_input, owner_id, 'Second Filter To Horse Weight (kg)', min_value=0.0, max_value=999.9, step=0.1, key=second_filter_key(owner_id, 'weight_to'), disabled=_bd_exact_checked(owner_id, 'second_weight'))
        second_filter_weight_to = _bd_exact_value(owner_id, 'second_weight', second_filter_weight_from, second_filter_weight_to)
        _rs_range_slider(owner_id, 'Second Filter Horse Weight range slider (kg)', second_filter_key(owner_id, 'weight_from'), second_filter_key(owner_id, 'weight_to'), 'weight', exact_name='second_weight')
    second_selected_filters = {'horse_id': selected_horse_id, 'horse_owner_id': selected_horse_owner_id, 'jockey_id': selected_jockey_id, 'previous_jockey_id': selected_previous_jockey_id, 'trainer_id': selected_trainer_id, 'breeding_farm_id': selected_breeding_farm_id, 'stallion_id': selected_stallion_id, 'broodmare_sire_id': selected_broodmare_sire_id, 'previous_venue_id': selected_previous_venue_id, 'race_name_id': selected_race_name_id, 'race_class_id': rf_second_class_id}
    second_filtered_checklists = filter_checklists(checklists=first_filtered_checklists, selected_filters=second_selected_filters, selected_venue_ids=second_selected_venue_ids, criteria_filters=second_filter_criteria, criteria_mode=second_criteria_mode, distance_from=second_filter_distance_from, distance_to=second_filter_distance_to, previous_distance_from=second_filter_previous_distance_from, previous_distance_to=second_filter_previous_distance_to, interval_days_from=second_filter_interval_days_from, interval_days_to=second_filter_interval_days_to, enable_weight_change_filter=second_filter_enable_weight_change_filter, weight_change_from=second_filter_weight_change_from, weight_change_to=second_filter_weight_change_to, date_from=second_filter_date_from, date_to=second_filter_date_to, memo_keyword=second_filter_memo_keyword, program_number=second_filter_program_number, number_of_horses=second_filter_number_of_horses, finished_places=second_filter_places, exclude_finished_places=second_exclude_finished_places, odds_from=second_filter_odds_from, odds_to=second_filter_odds_to, prize_from=second_filter_prize_from, prize_to=second_filter_prize_to, enable_bracket_filter=second_enable_bracket_filter, bracket_from=second_filter_bracket_from, bracket_to=second_filter_bracket_to, enable_horse_filter=second_enable_horse_filter, horse_from=second_filter_horse_from, horse_to=second_filter_horse_to, enable_weight_filter=second_enable_weight_filter, weight_from=second_filter_weight_from, weight_to=second_filter_weight_to, enable_distance_filter=st.session_state.get(second_filter_key(owner_id, 'enable_distance_filter'), False), enable_previous_distance_filter=st.session_state.get(second_filter_key(owner_id, 'enable_previous_distance_filter'), False), enable_interval_days_filter=st.session_state.get(second_filter_key(owner_id, 'enable_interval_days_filter'), False))
    return (second_filtered_checklists, True)





# -------------------------------------------------
# Checklist Review
# -------------------------------------------------

# CHECKLIST_REVIEW_STACKED_COUNT_CHARTS_V1
# DOMINANCE_TOOLTIP_STATS_V1
def _dom_stats(entries):
    from datetime import date

    def mean(items, key):
        values = [e.get(key) for e in items if isinstance(e.get(key), (int, float)) and not isinstance(e.get(key), bool)]
        return sum(values) / len(values) if values else None

    finished = [e for e in entries if str(e.get("finished_place") or "").strip().isdecimal()]
    wins = [e for e in finished if str(e.get("finished_place")).strip() == "1"]
    top3 = [e for e in finished if str(e.get("finished_place")).strip() in ("1", "2", "3")]
    prize, distance, interval = mean(entries, "prize"), mean(top3, "distance"), mean(top3, "interval_days")
    today = date.today()

    def latest(items):
        days = [d for d in (parse_race_date(e.get("date_of_race")) for e in items) if d is not None]
        return max(days, default=None)

    def when(day):
        return (day.isoformat(), f"{(today - day).days:,} days") if day else ("N/A", "N/A")

    last_all, last_top = when(latest(entries)), when(latest(top3))

    def rate(items):
        return f"{len(items) / len(finished):.1%} ({len(items)}/{len(finished)})" if finished else "N/A"

    return [
        ["Avg prize (all records)", f"¥{prize:,.0f}" if prize is not None else "N/A"],
        ["Top-3 rate", rate(top3)],
        ["Win rate", rate(wins)],
        ["Avg distance (top 3)", f"{distance:,.0f} m" if distance is not None else "N/A"],
        ["Avg days since last race (top 3)", f"{interval:,.0f} days" if interval is not None else "N/A"],
        ["Last matched date", last_all[0]],
        ["Days until today", last_all[1]],
        ["Last matched date (top 3)", last_top[0]],
        ["Days until today (top 3)", last_top[1]],
    ]

def _review_count_chart_rows(counts, labels, total, top_limit=20, members=None):
    import heapq

    if total <= 0:
        return []

    ranked = heapq.nsmallest(
        top_limit,
        counts.items(),
        key=lambda item: (
            -item[1],
            labels[item[0]].casefold(),
            repr(item[0]),
        ),
    )

    rows = []
    shown_count = 0

    for order, (category_key, count) in enumerate(ranked):
        label = labels[category_key]

        # Unique legend keys keep identically named entities separate.
        legend_key = f"{order + 1}. {label}"

        rows.append(
            {
                "bar": "Share of selected records",
                "category": label,
                "legend_key": legend_key,
                "count": count,
                "share": count / total,
                "order": order,
                "stats": _dom_stats(members.get(category_key, [])) if members is not None else [],
            }
        )
        shown_count += count

    remainder = total - shown_count
    shown_keys = {key for key, _ in ranked}
    leftover = [e for k, items in (members or {}).items() if k not in shown_keys for e in items]

    if remainder > 0:
        rows.append(
            {
                "bar": "Share of selected records",
                "category": "Other (remaining categories)",
                "legend_key": "Other (remaining categories)",
                "count": remainder,
                "share": remainder / total,
                "order": len(rows),
                "stats": _dom_stats(leftover) if members is not None else [],
            }
        )

    return rows


# APPLE_TOUCH_STACKED_CHART_TOOLTIP_V1
# STACKED_BAR_CHART_TEXT_CONTRAST_V1
def _render_review_stacked_count_chart(title, rows, total, category_count):
    import json
    import math
    import streamlit.components.v1 as components
    st.markdown(f'### {title}')
    if not rows or total <= 0:
        st.info('No matching records to chart.')
        return
    largest = rows[0]
    st.caption(f"{total:,} checklist record(s) across {category_count:,} categories. Largest: {largest['category']} — {largest['count']:,} ({largest['share']:.1%}).")
    palette = ['#2563EB', '#F97316', '#10B981', '#EF4444', '#8B5CF6', '#06B6D4', '#D97706', '#DB2777', '#65A30D', '#4F46E5', '#0D9488', '#DC2626', '#9333EA', '#0284C7', '#CA8A04', '#BE185D', '#16A34A', '#7C3AED', '#0891B2', '#EA580C']
    chart_rows = []
    for index, row in enumerate(rows):
        count = float(row['count'])
        if not math.isfinite(count) or count <= 0:
            continue
        category = str(row['category'])
        chart_rows.append({'category': category, 'count': count, 'share': count / total, 'stats': row.get('stats') or [], 'color': '#9CA3AF' if category == 'Other (remaining categories)' else palette[index % len(palette)]})
    if not chart_rows:
        st.info('No valid chart counts.')
        return
    payload = json.dumps({'title': str(title), 'total': int(total), 'rows': chart_rows}, ensure_ascii=True, allow_nan=False)
    payload = payload.replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026')
    template = '\n<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">\n<style>\n    :root {\n        color-scheme: dark;\n        --foreground: #f8fafc;\n        --background: #111827;\n        --border: #94a3b8;\n        --muted: #cbd5e1;\n    }\n\n    * {\n        box-sizing: border-box;\n    }\n\n    html {\n        color: #f8fafc !important;\n        background: #111827 !important;\n    }\n\n    body {\n        margin: 0;\n        padding: 10px 8px;\n        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;\n        font-size: 13px;\n        color: #f8fafc !important;\n        background: #111827 !important;\n        -webkit-text-fill-color: #f8fafc;\n    }\n\n    .hint {\n        margin: 0 0 12px;\n        color: #cbd5e1 !important;\n        -webkit-text-fill-color: #cbd5e1 !important;\n        font-size: 12px;\n    }\n\n    .bar {\n        display: flex;\n        width: 100%;\n        height: 48px;\n        overflow: hidden;\n        border-radius: 6px;\n        background: #334155;\n    }\n\n    .segment {\n        display: block;\n        flex-shrink: 0;\n        min-width: 0;\n        height: 100%;\n        margin: 0;\n        padding: 0;\n        border: 0;\n        border-radius: 0;\n        appearance: none;\n        -webkit-appearance: none;\n        -webkit-tap-highlight-color: transparent;\n        touch-action: manipulation;\n        cursor: pointer;\n    }\n\n    .segment:hover,\n    .segment:focus-visible,\n    .segment.selected {\n        box-shadow: inset 0 0 0 3px #ffffff;\n        outline: none;\n    }\n\n    .axis {\n        display: flex;\n        justify-content: space-between;\n        gap: 8px;\n        margin-top: 7px;\n        color: #cbd5e1 !important;\n        font-size: 11px;\n    }\n\n    .axis span {\n        color: #cbd5e1 !important;\n        -webkit-text-fill-color: #cbd5e1 !important;\n    }\n\n    .legend {\n        display: grid;\n        grid-template-columns: repeat(2, minmax(0, 1fr));\n        gap: 6px 12px;\n        margin-top: 16px;\n        max-height: 190px;\n        overflow-y: auto;\n        overscroll-behavior: contain;\n        padding: 3px;\n        color: #f8fafc !important;\n        background: #111827 !important;\n        scrollbar-color: #64748b #111827;\n    }\n\n    .legend-item {\n        display: flex;\n        align-items: center;\n        gap: 7px;\n        min-width: 0;\n        padding: 5px;\n        border: 0;\n        border-radius: 4px;\n        font: inherit;\n        color: #f8fafc !important;\n        -webkit-text-fill-color: #f8fafc !important;\n        background: #111827 !important;\n        text-align: left;\n        cursor: pointer;\n        touch-action: manipulation;\n        opacity: 1;\n    }\n\n    .legend-item:hover {\n        background: #1e293b !important;\n    }\n\n    .legend-item:focus-visible {\n        outline: 2px solid #ffffff;\n        outline-offset: -2px;\n        background: #1e293b !important;\n    }\n\n    .swatch {\n        width: 11px;\n        height: 11px;\n        flex: 0 0 11px;\n        border-radius: 2px;\n    }\n\n    .legend-label {\n        overflow: hidden;\n        text-overflow: ellipsis;\n        white-space: nowrap;\n        font-size: 12px;\n        color: #f8fafc !important;\n        -webkit-text-fill-color: #f8fafc !important;\n    }\n\n    #tooltip {\n        position: fixed;\n        z-index: 1000;\n        max-width: min(300px, calc(100vw - 16px));\n        padding: 11px 13px;\n        border: 1px solid #94a3b8;\n        border-radius: 11px;\n        color: #f8fafc !important;\n        background: #1e293b !important;\n        box-shadow: 0 6px 24px rgba(0, 0, 0, 0.45);\n        pointer-events: none;\n        overflow-wrap: anywhere;\n        font-size: 13px;\n        line-height: 1.5;\n    }\n\n    #tooltip[hidden] {\n        display: none;\n    }\n\n    #tooltip-title,\n    #tooltip-count,\n    #tooltip-share {\n        color: #f8fafc !important;\n        -webkit-text-fill-color: #f8fafc !important;\n    }\n\n    .tooltip-title {\n        font-weight: 700;\n        margin-bottom: 3px;\n    }\n\n    .tooltip-note {\n        margin-top: 4px;\n        font-size: 11px;\n        color: #cbd5e1 !important;\n        -webkit-text-fill-color: #cbd5e1 !important;\n    }\n</style>\n</head>\n<body>\n<p class="hint">\n    Tap a segment or legend item for details. Tap outside to dismiss.\n</p>\n\n<div id="bar" class="bar" role="group"></div>\n\n<div class="axis" aria-hidden="true">\n    <span>0</span>\n    <span>Checklist record count</span>\n    <span id="total"></span>\n</div>\n\n<div id="legend" class="legend" role="group" aria-label="Chart categories"></div>\n\n<div id="tooltip" role="tooltip" hidden>\n    <div id="tooltip-title" class="tooltip-title"></div>\n    <div id="tooltip-count"></div>\n    <div id="tooltip-share"></div><div id="tooltip-stats" style="margin-top:4px;font-size:12px"></div>\n    <div class="tooltip-note">Tap outside to close</div>\n</div>\n\n<script>\n"use strict";\n\nconst chart = __CHART_DATA__;\nconst bar = document.getElementById("bar");\nconst legend = document.getElementById("legend");\nconst tooltip = document.getElementById("tooltip");\nconst segments = [];\nconst numberFormat = new Intl.NumberFormat(undefined, {\n    maximumFractionDigits: 0\n});\nconst percentFormat = new Intl.NumberFormat(undefined, {\n    style: "percent",\n    maximumFractionDigits: 1\n});\n\nlet pinned = false;\nlet activeIndex = null;\nlet anchorElement = null;\n\nbar.setAttribute("aria-label", chart.title);\ndocument.getElementById("total").textContent = numberFormat.format(chart.total);\n\nfunction positionTooltip(element) {\n    const rect = element.getBoundingClientRect();\n\n    tooltip.style.left = "8px";\n    tooltip.style.top = "8px";\n\n    const width = tooltip.offsetWidth;\n    const height = tooltip.offsetHeight;\n    const viewportWidth = document.documentElement.clientWidth;\n    const viewportHeight = document.documentElement.clientHeight;\n\n    const center = rect.left + rect.width / 2;\n    const left = Math.max(\n        8,\n        Math.min(center - width / 2, viewportWidth - width - 8)\n    );\n\n    let top = rect.bottom + 10;\n\n    if (top + height > viewportHeight - 8) {\n        top = rect.top - height - 10;\n    }\n\n    top = Math.max(8, Math.min(top, viewportHeight - height - 8));\n\n    tooltip.style.left = left + "px";\n    tooltip.style.top = top + "px";\n}\n\nfunction showTooltip(index, element) {\n    const row = chart.rows[index];\n\n    if (activeIndex !== null) {\n        segments[activeIndex].classList.remove("selected");\n    }\n\n    activeIndex = index;\n    anchorElement = element;\n    segments[index].classList.add("selected");\n\n    document.getElementById("tooltip-title").textContent = row.category;\n    document.getElementById("tooltip-count").textContent =\n        "Record count: " + numberFormat.format(row.count);\n    document.getElementById("tooltip-share").textContent =\n        "Share: " + percentFormat.format(row.share);\n    const statsBox = document.getElementById("tooltip-stats");\n    statsBox.textContent = "";\n    (row.stats || []).forEach(function(pair) {\n        const line = document.createElement("div");\n        line.textContent = pair[0] + ": " + pair[1];\n        statsBox.appendChild(line);\n    });\n\n    tooltip.hidden = false;\n    positionTooltip(element);\n}\n\nfunction hideTooltip() {\n    if (activeIndex !== null) {\n        segments[activeIndex].classList.remove("selected");\n    }\n\n    tooltip.hidden = true;\n    activeIndex = null;\n    anchorElement = null;\n    pinned = false;\n}\n\nfunction bindInteractions(element, index) {\n    element.dataset.chartIndex = String(index);\n    element.setAttribute("aria-describedby", "tooltip");\n\n    // Click is the common activation path for touch, mouse, and keyboard.\n    // No preventDefault on touchstart, so vertical page scrolling remains usable.\n    element.addEventListener("click", function(event) {\n        event.stopPropagation();\n        pinned = true;\n        showTooltip(index, element);\n    });\n\n    element.addEventListener("pointerenter", function(event) {\n        if (event.pointerType === "mouse" && !pinned) {\n            showTooltip(index, element);\n        }\n    });\n\n    element.addEventListener("pointerleave", function(event) {\n        if (event.pointerType === "mouse" && !pinned) {\n            hideTooltip();\n        }\n    });\n\n    element.addEventListener("focus", function() {\n        if (!pinned) {\n            showTooltip(index, element);\n        }\n    });\n\n    element.addEventListener("blur", function() {\n        if (!pinned) {\n            hideTooltip();\n        }\n    });\n}\n\nchart.rows.forEach(function(row, index) {\n    const label =\n        row.category + ": " +\n        numberFormat.format(row.count) + " records, " +\n        percentFormat.format(row.share);\n\n    const segment = document.createElement("button");\n    segment.type = "button";\n    segment.className = "segment";\n    segment.style.width = (row.share * 100) + "%";\n    segment.style.backgroundColor = row.color;\n    segment.setAttribute("aria-label", label);\n\n    segments.push(segment);\n    bindInteractions(segment, index);\n    bar.appendChild(segment);\n\n    // Legend buttons also expose very narrow segments to touch users.\n    const legendItem = document.createElement("button");\n    legendItem.type = "button";\n    legendItem.className = "legend-item";\n    legendItem.setAttribute("aria-label", label);\n\n    const swatch = document.createElement("span");\n    swatch.className = "swatch";\n    swatch.style.backgroundColor = row.color;\n    swatch.setAttribute("aria-hidden", "true");\n\n    const legendLabel = document.createElement("span");\n    legendLabel.className = "legend-label";\n    legendLabel.textContent =\n        row.category + " (" + numberFormat.format(row.count) + ")";\n\n    legendItem.appendChild(swatch);\n    legendItem.appendChild(legendLabel);\n    bindInteractions(legendItem, index);\n    legend.appendChild(legendItem);\n});\n\ndocument.addEventListener("click", function(event) {\n    if (!event.target.closest("[data-chart-index]")) {\n        hideTooltip();\n    }\n});\n\ndocument.addEventListener("keydown", function(event) {\n    if (event.key === "Escape") {\n        hideTooltip();\n    }\n});\n\nwindow.addEventListener("resize", function() {\n    if (!tooltip.hidden && anchorElement) {\n        positionTooltip(anchorElement);\n    }\n});\n\ndocument.addEventListener("scroll", function() {\n    if (!tooltip.hidden && anchorElement) {\n        positionTooltip(anchorElement);\n    }\n}, true);\n</script>\n</body>\n</html>\n'
    components.html(template.replace('__CHART_DATA__', payload), height=420, scrolling=False)




# TRAINER_STALLION_STACKED_COUNT_CHARTS_V1
def render_review_stacked_count_charts(owner_id, first_filtered_checklists, second_filtered_checklists=None, second_filter_enabled=False):
    from collections import Counter
    show_charts = st.checkbox('Show venue, jockey, trainer, stallion, owner, farm, region and broodmare sire count charts', value=False, key=f'review_stacked_count_charts_visible_20261125_{owner_id}')
    if not show_charts:
        return
    st.subheader('Venue, Jockey, Trainer, Stallion, Owner, Farm, Region and Broodmare Sire Dominance')
    use_second_filter = False
    if second_filter_enabled:
        use_second_filter = st.checkbox('Use second-filter results for these charts', value=False, key=f'review_stacked_count_charts_second_filter_{owner_id}')
    if use_second_filter:
        records = second_filtered_checklists if second_filtered_checklists is not None else []
        scope = 'Second-filter results'
    else:
        records = first_filtered_checklists
        scope = 'First-filter results'
    st.caption(f'Scope: {scope}, before pagination. Each checklist contributes one count to each chart: venue, jockey, trainer, stallion, horse owner, breeding farm, breeding region and broodmare sire. Missing selections are included as separate categories. These charts show record concentration, not win rates. Largest individual category is at the left; smaller categories follow. Any combined Other segment is last.')
    total = len(records)
    if total == 0:
        st.info('No matching checklist records for the selected chart scope.')
        return
    venue_counts = Counter()
    jockey_counts = Counter()
    trainer_counts = Counter()
    stallion_counts = Counter()
    venue_labels = {}
    jockey_labels = {}
    trainer_labels = {}
    stallion_labels = {}
    venue_members = {}
    jockey_members = {}
    trainer_members = {}
    stallion_members = {}
    for entry in records:
        venue_id = entry.get('venue_id')
        venue_name = clean_text(entry.get('venue_name'))
        if venue_id is not None:
            venue_key = ('id', venue_id)
            venue_label = venue_name or f'Venue #{venue_id}'
        elif venue_name and venue_name != 'No venue selected':
            venue_key = ('name', venue_name)
            venue_label = venue_name
        else:
            venue_key = ('missing',)
            venue_label = '(No venue selected)'
        venue_counts[venue_key] += 1
        venue_members.setdefault(venue_key, []).append(entry)
        venue_labels[venue_key] = venue_label
        jockey_id = entry.get('jockey_id')
        jockey_name = clean_text(entry.get('jockey_name'))
        if jockey_id is not None:
            jockey_key = ('id', jockey_id)
            jockey_label = jockey_name or f'Jockey #{jockey_id}'
        elif jockey_name and jockey_name != 'No jockey selected':
            jockey_key = ('name', jockey_name)
            jockey_label = jockey_name
        else:
            jockey_key = ('missing',)
            jockey_label = '(No jockey selected)'
        jockey_counts[jockey_key] += 1
        jockey_members.setdefault(jockey_key, []).append(entry)
        jockey_labels[jockey_key] = jockey_label
        trainer_id = entry.get('trainer_id')
        trainer_name = clean_text(entry.get('trainer_name'))
        if trainer_id is not None:
            trainer_key = ('id', trainer_id)
            trainer_label = trainer_name or f'Trainer #{trainer_id}'
        elif trainer_name and trainer_name != 'No trainer selected':
            trainer_key = ('name', trainer_name)
            trainer_label = trainer_name
        else:
            trainer_key = ('missing',)
            trainer_label = '(No trainer selected)'
        trainer_counts[trainer_key] += 1
        trainer_members.setdefault(trainer_key, []).append(entry)
        trainer_labels[trainer_key] = trainer_label
        stallion_id = entry.get('stallion_id')
        stallion_name = clean_text(entry.get('stallion_name'))
        if stallion_id is not None:
            stallion_key = ('id', stallion_id)
            stallion_label = stallion_name or f'Stallion #{stallion_id}'
        elif stallion_name and stallion_name != 'No stallion selected':
            stallion_key = ('name', stallion_name)
            stallion_label = stallion_name
        else:
            stallion_key = ('missing',)
            stallion_label = '(No stallion selected)'
        stallion_counts[stallion_key] += 1
        stallion_members.setdefault(stallion_key, []).append(entry)
        stallion_labels[stallion_key] = stallion_label
    venue_rows = _review_count_chart_rows(venue_counts, venue_labels, total, members=venue_members)
    jockey_rows = _review_count_chart_rows(jockey_counts, jockey_labels, total, members=jockey_members)
    trainer_rows = _review_count_chart_rows(trainer_counts, trainer_labels, total, members=trainer_members)
    stallion_rows = _review_count_chart_rows(stallion_counts, stallion_labels, total, members=stallion_members)
    _render_review_stacked_count_chart('Venue Count', venue_rows, total, len(venue_counts))
    _render_review_stacked_count_chart('Jockey Count', jockey_rows, total, len(jockey_counts))
    _render_review_stacked_count_chart('Trainer Count', trainer_rows, total, len(trainer_counts))
    _render_review_stacked_count_chart('Stallion Count', stallion_rows, total, len(stallion_counts))
    for title, prefix, noun in (
        ('Horse Owner Count', 'horse_owner', 'horse owner'),
        ('Breeding Farm Count', 'breeding_farm', 'breeding farm'),
        ('Breeding Region Count', 'breeding_region', 'breeding region'),
        ('Broodmare Sire Count', 'broodmare_sire', 'broodmare sire'),
    ):
        extra_counts = Counter()
        extra_labels = {}
        extra_members = {}
        for entry in records:
            extra_id = entry.get(prefix + '_id')
            extra_name = clean_text(entry.get(prefix + '_name'))
            if extra_id is not None:
                extra_key = ('id', extra_id)
                extra_label = extra_name or f'{noun.title()} #{extra_id}'
            elif extra_name and not extra_name.startswith('No '):
                extra_key = ('name', extra_name)
                extra_label = extra_name
            else:
                extra_key = ('missing',)
                extra_label = f'(No {noun} selected)'
            extra_counts[extra_key] += 1
            extra_labels[extra_key] = extra_label
            extra_members.setdefault(extra_key, []).append(entry)
        _render_review_stacked_count_chart(title, _review_count_chart_rows(extra_counts, extra_labels, total, members=extra_members), total, len(extra_counts))




# CHECKLIST_FILTER_HISTORY_V1
FILTER_HISTORY_LIMIT = 100


def _filter_history_session_key(owner_id):
    return f"checklist_filter_history_{owner_id}"


def _filter_history_fields():
    # Pagination is display state, not a filter condition.
    return [
        name
        for name in get_filter_defaults()
        if name not in {"page_size", "page_number"}
    ]


def _capture_review_filter_configuration(owner_id):
    from copy import deepcopy

    defaults = get_filter_defaults()
    fields = _filter_history_fields()

    first = {
        name: deepcopy(
            st.session_state.get(
                saved_filter_key(owner_id, name),
                defaults[name],
            )
        )
        for name in fields
    }

    second = {
        name: deepcopy(
            st.session_state.get(
                second_filter_key(owner_id, name),
                defaults[name],
            )
        )
        for name in fields
    }

    return {
        "first": first,
        "second": second,
        "second_enabled": bool(
            st.session_state.get(
                second_filter_key(owner_id, "enabled"),
                False,
            )
        ),
        "active_filter_title": st.session_state.get(
            saved_filter_key(owner_id, "active_filter_title"),
            "",
        ),
    }


def _review_filter_configurations_equal(left, right):
    # A saved-filter title is metadata, not a filtering condition.
    return (
        left["first"] == right["first"]
        and left["second"] == right["second"]
        and left["second_enabled"] == right["second_enabled"]
    )


def _record_review_filter_history(owner_id):
    from copy import deepcopy

    key = _filter_history_session_key(owner_id)
    current = _capture_review_filter_configuration(owner_id)
    history = st.session_state.get(key)

    if not isinstance(history, dict) or not history.get("entries"):
        st.session_state[key] = {
            "entries": [deepcopy(current)],
            "position": 0,
        }
        return

    entries = history["entries"]
    position = max(
        0,
        min(int(history.get("position", 0)), len(entries) - 1),
    )

    if _review_filter_configurations_equal(
        entries[position],
        current,
    ):
        # Update metadata without adding a duplicate configuration.
        entries[position]["active_filter_title"] = current[
            "active_filter_title"
        ]
        history["position"] = position
        st.session_state[key] = history
        return

    # A changed configuration after backward navigation starts a new branch.
    entries = entries[:position + 1]
    entries.append(deepcopy(current))

    if len(entries) > FILTER_HISTORY_LIMIT:
        entries = entries[-FILTER_HISTORY_LIMIT:]

    st.session_state[key] = {
        "entries": entries,
        "position": len(entries) - 1,
    }


def _restore_review_filter_configuration(owner_id, configuration):
    from copy import deepcopy
    defaults = get_filter_defaults()
    reset_filter_values(owner_id)
    reset_second_filter_values(owner_id)
    for name in _filter_history_fields():
        if not _review_is_protected_filter_widget(saved_filter_key(owner_id, name), owner_id):
            st.session_state[saved_filter_key(owner_id, name)] = deepcopy(configuration['first'].get(name, defaults[name]))
        if not _review_is_protected_filter_widget(second_filter_key(owner_id, name), owner_id):
            st.session_state[second_filter_key(owner_id, name)] = deepcopy(configuration['second'].get(name, defaults[name]))
    if not _review_is_protected_filter_widget(saved_filter_key(owner_id, 'active_filter_title'), owner_id):
        st.session_state[saved_filter_key(owner_id, 'active_filter_title')] = configuration.get('active_filter_title', '')
    if not _review_is_protected_filter_widget(second_filter_key(owner_id, 'enabled'), owner_id):
        st.session_state[second_filter_key(owner_id, 'enabled')] = bool(configuration.get('second_enabled', False))
    first_version_key = filter_load_version_key(owner_id)
    second_version_key = second_filter_load_version_key(owner_id)
    if not _review_is_protected_filter_widget(first_version_key, owner_id):
        st.session_state[first_version_key] = int(st.session_state.get(first_version_key, 0)) + 1
    if not _review_is_protected_filter_widget(second_version_key, owner_id):
        st.session_state[second_version_key] = int(st.session_state.get(second_version_key, 0)) + 1
    for key_function in (saved_filter_key, second_filter_key):
        if not _review_is_protected_filter_widget(key_function(owner_id, 'page_number'), owner_id):
            st.session_state[key_function(owner_id, 'page_number')] = 1
    if not _review_is_protected_filter_widget(saved_filter_key(owner_id, 'page_number_input'), owner_id):
        st.session_state[saved_filter_key(owner_id, 'page_number_input')] = 1
    st.session_state.pop('selected_review_checklist_id', None)



def _navigate_review_filter_history(owner_id, direction):
    key = _filter_history_session_key(owner_id)
    history = st.session_state.get(key)

    if not isinstance(history, dict):
        return

    entries = history.get("entries") or []

    if not entries:
        return

    position = int(history.get("position", 0))
    target = position + direction

    if target < 0 or target >= len(entries):
        return

    _restore_review_filter_configuration(
        owner_id,
        entries[target],
    )

    history["position"] = target
    st.session_state[key] = history


# CLEAR_FILTER_HISTORY_BUTTON_V1
def _clear_review_filter_history(owner_id):
    from copy import deepcopy

    current = _capture_review_filter_configuration(owner_id)

    st.session_state[_filter_history_session_key(owner_id)] = {
        "entries": [deepcopy(current)],
        "position": 0,
    }


# REVIEW_FILTER_BUTTON_ALIGNMENT_V1
def render_review_filter_history(owner_id):
    _record_review_filter_history(owner_id)
    history = st.session_state[_filter_history_session_key(owner_id)]
    entries = history['entries']
    position = history['position']
    pass
    previous_column, next_column, clear_column = st.columns(3)
    with previous_column:
        st.button('Last Filter', key=f'review_filter_history_previous_{owner_id}', type='secondary', disabled=position <= 0, on_click=_navigate_review_filter_history, args=(owner_id, -1), width='stretch')
    with next_column:
        st.button('Next Filter', key=f'review_filter_history_next_{owner_id}', type='secondary', disabled=position >= len(entries) - 1, on_click=_navigate_review_filter_history, args=(owner_id, 1), width='stretch')
    with clear_column:
        st.button('Clear History', key=f'review_filter_history_clear_{owner_id}', type='primary', disabled=len(entries) <= 1, on_click=_clear_review_filter_history, args=(owner_id,), help='Remove previous and forward history while keeping the currently applied filters.', width='stretch')
    st.caption(f'Configuration {position + 1} of {len(entries)}')






# OPTIONAL_WEIGHT_STANDARD_DISTRIBUTION_V1
# WEIGHT_CHART_RANGE_350_TO_650_V1
# WEIGHT_CHART_TOP_THREE_CONDITION_V1
# WEIGHT_CHART_FIXED_FIVE_KG_BINS_V1
# TOUCH_WEIGHT_HISTOGRAM_TOOLTIPS_V1
def _render_touch_weight_histogram(data, spec=None, **kwargs):
    import json
    import streamlit.components.v1 as components
    bins = [{'lower': float(lower), 'upper': float(upper), 'count': int(count)} for lower, upper, count in data[['from_weight', 'to_weight', 'count']].itertuples(index=False, name=None)]
    references = []
    for layer in (spec or {}).get('layer', []):
        values = layer.get('data', {}).get('values', [])
        for value in values:
            if 'weight' in value and 'reference' in value:
                references.append({'weight': float(value['weight']), 'label': str(value['reference'])})
    payload = json.dumps({'bins': bins, 'references': references}, ensure_ascii=True, allow_nan=False)
    payload = payload.replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026')
    template = '\n<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">\n<style>\n* { box-sizing: border-box; }\nhtml, body {\n    margin: 0;\n    background: #111827;\n    color: #f8fafc;\n    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;\n    color-scheme: dark;\n}\nbody { padding: 10px; }\n.hint {\n    font-size: 12px;\n    color: #cbd5e1;\n    margin: 0 0 8px;\n}\nsvg {\n    display: block;\n    width: 100%;\n    height: 235px;\n    overflow: visible;\n}\n.hit {\n    cursor: pointer;\n    touch-action: manipulation;\n    -webkit-tap-highlight-color: transparent;\n}\n.hit:focus { outline: none; }\n.highlight { stroke: #ffffff; stroke-width: 2; }\n.legend {\n    display: flex;\n    flex-wrap: wrap;\n    gap: 6px 14px;\n    font-size: 12px;\n    margin: 4px 0 10px;\n}\nlabel { display: block; font-size: 12px; margin-bottom: 5px; }\nselect {\n    width: 100%;\n    min-height: 42px;\n    padding: 8px;\n    border: 1px solid #94a3b8;\n    border-radius: 6px;\n    background: #1e293b;\n    color: #f8fafc;\n    font-size: 16px;\n}\n#tip {\n    position: fixed;\n    z-index: 10;\n    max-width: calc(100vw - 20px);\n    padding: 10px 13px;\n    border: 1px solid #94a3b8;\n    border-radius: 10px;\n    background: #1e293b;\n    color: #ffffff;\n    box-shadow: 0 5px 18px rgba(0,0,0,.4);\n    font-size: 13px;\n    line-height: 1.5;\n    pointer-events: none;\n}\n#tip[hidden] { display: none; }\n#tip-title { font-weight: 700; }\n</style>\n</head>\n<body>\n<p class="hint">Tap a bar for its 5 kg range and record count.</p>\n<svg id="chart" role="group" aria-label="Horse-weight histogram"></svg>\n<div id="legend" class="legend"></div>\n<label for="range">Select a range, including empty bins</label>\n<select id="range">\n    <option value="">Select a 5 kg range</option>\n</select>\n<div id="tip" role="tooltip" hidden>\n    <div id="tip-title"></div>\n    <div id="tip-count"></div>\n    <div id="tip-boundary"></div>\n</div>\n<script>\n"use strict";\nconst data = __DATA__;\nconst svg = document.getElementById("chart");\nconst tip = document.getElementById("tip");\nconst selector = document.getElementById("range");\nconst ns = "http://www.w3.org/2000/svg";\nconst colors = {\n    "Mean": "#fbbf24",\n    "Mean - 1 SD": "#f472b6",\n    "Mean + 1 SD": "#34d399"\n};\nlet pinned = false;\nlet active = null;\nlet activeAnchor = null;\nlet bars = [];\n\nfunction element(tag, attributes, text) {\n    const item = document.createElementNS(ns, tag);\n    Object.keys(attributes).forEach(function(key) {\n        item.setAttribute(key, attributes[key]);\n    });\n    if (text !== undefined) item.textContent = text;\n    svg.appendChild(item);\n    return item;\n}\n\nfunction positionTip(anchor) {\n    const rect = anchor.getBoundingClientRect();\n    tip.style.left = "10px";\n    tip.style.top = "10px";\n    const width = tip.offsetWidth;\n    const height = tip.offsetHeight;\n    const vw = document.documentElement.clientWidth;\n    const vh = document.documentElement.clientHeight;\n    const left = Math.max(\n        10,\n        Math.min(rect.left + rect.width / 2 - width / 2, vw - width - 10)\n    );\n    let top = rect.top - height - 8;\n    if (top < 8) top = rect.bottom + 8;\n    top = Math.max(8, Math.min(top, vh - height - 8));\n    tip.style.left = left + "px";\n    tip.style.top = top + "px";\n}\n\nfunction show(index, anchor) {\n    const bin = data.bins[index];\n    if (active !== null) bars[active].classList.remove("highlight");\n    active = index;\n    activeAnchor = anchor;\n    bars[index].classList.add("highlight");\n\n    document.getElementById("tip-title").textContent =\n        bin.lower + "–" + bin.upper + " kg";\n    document.getElementById("tip-count").textContent =\n        "Records: " + bin.count.toLocaleString();\n    document.getElementById("tip-boundary").textContent =\n        index === data.bins.length - 1\n        ? "Both endpoints included"\n        : "Lower bound included; upper bound excluded";\n\n    tip.hidden = false;\n    positionTip(anchor);\n}\n\nfunction hide() {\n    if (active !== null) bars[active].classList.remove("highlight");\n    active = null;\n    activeAnchor = null;\n    pinned = false;\n    tip.hidden = true;\n}\n\ndata.bins.forEach(function(bin, index) {\n    const option = document.createElement("option");\n    option.value = String(index);\n    option.textContent =\n        bin.lower + "–" + bin.upper + " kg — " + bin.count + " records";\n    selector.appendChild(option);\n});\n\nselector.addEventListener("change", function() {\n    if (selector.value === "") {\n        hide();\n        return;\n    }\n    pinned = true;\n    show(Number(selector.value), selector);\n});\n\nfunction draw() {\n    hide();\n    svg.replaceChildren();\n    bars = [];\n\n    const width = Math.max(280, svg.clientWidth);\n    const height = 235;\n    const left = 38;\n    const right = 10;\n    const top = 14;\n    const bottom = 42;\n    const plotWidth = width - left - right;\n    const plotHeight = height - top - bottom;\n    const maximum = Math.max(1, ...data.bins.map(function(b) {\n        return b.count;\n    }));\n    const upperCount = Math.max(1, Math.ceil(maximum * 1.12));\n    const x = function(weight) {\n        return left + (weight - 350) / 300 * plotWidth;\n    };\n    const y = function(count) {\n        return top + plotHeight - count / upperCount * plotHeight;\n    };\n\n    svg.setAttribute("viewBox", "0 0 " + width + " " + height);\n\n    const ticks = [...new Set([\n        0,\n        Math.round(upperCount / 2),\n        upperCount\n    ])];\n\n    ticks.forEach(function(tick) {\n        element("line", {\n            x1: left, x2: width - right,\n            y1: y(tick), y2: y(tick),\n            stroke: "#334155"\n        });\n        element("text", {\n            x: left - 6, y: y(tick) + 4,\n            "text-anchor": "end",\n            fill: "#cbd5e1", "font-size": 11\n        }, tick);\n    });\n\n    [350, 400, 450, 500, 550, 600, 650].forEach(function(tick) {\n        element("text", {\n            x: x(tick), y: height - 24,\n            "text-anchor": "middle",\n            fill: "#f8fafc", "font-size": 10\n        }, tick);\n    });\n\n    element("text", {\n        x: left + plotWidth / 2, y: height - 5,\n        "text-anchor": "middle",\n        fill: "#cbd5e1", "font-size": 11\n    }, "Horse weight (kg)");\n\n    element("text", {\n        x: left, y: 10,\n        fill: "#cbd5e1", "font-size": 10\n    }, "Records");\n\n    data.bins.forEach(function(bin) {\n        const bar = element("rect", {\n            x: x(bin.lower) + 0.5,\n            y: y(bin.count),\n            width: Math.max(0.5, x(bin.upper) - x(bin.lower) - 1),\n            height: top + plotHeight - y(bin.count),\n            fill: "#60a5fa"\n        });\n        bars.push(bar);\n    });\n\n    data.references.forEach(function(reference) {\n        if (reference.weight < 350 || reference.weight > 650) return;\n        element("line", {\n            x1: x(reference.weight), x2: x(reference.weight),\n            y1: top, y2: top + plotHeight,\n            stroke: colors[reference.label] || "#ffffff",\n            "stroke-width": 2,\n            "pointer-events": "none"\n        });\n    });\n\n    // Full-height transparent targets also allow empty bins to be tapped.\n    data.bins.forEach(function(bin, index) {\n        const hit = element("rect", {\n            x: x(bin.lower),\n            y: top,\n            width: x(bin.upper) - x(bin.lower),\n            height: plotHeight,\n            fill: "transparent",\n            class: "hit",\n            tabindex: 0,\n            role: "button",\n            "aria-label":\n                bin.lower + " to " + bin.upper + " kg, " +\n                bin.count + " records",\n            "aria-describedby": "tip"\n        });\n\n        hit.addEventListener("click", function(event) {\n            event.stopPropagation();\n            pinned = true;\n            selector.value = String(index);\n            show(index, hit);\n        });\n\n        hit.addEventListener("pointerenter", function(event) {\n            if (event.pointerType === "mouse" && !pinned) show(index, hit);\n        });\n\n        hit.addEventListener("pointerleave", function(event) {\n            if (event.pointerType === "mouse" && !pinned) hide();\n        });\n\n        hit.addEventListener("focus", function() {\n            if (!pinned) show(index, hit);\n        });\n\n        hit.addEventListener("blur", function() {\n            if (!pinned) hide();\n        });\n\n        hit.addEventListener("keydown", function(event) {\n            if (event.key === "Enter" || event.key === " ") {\n                event.preventDefault();\n                pinned = true;\n                selector.value = String(index);\n                show(index, hit);\n            }\n        });\n    });\n}\n\nconst legend = document.getElementById("legend");\ndata.references.forEach(function(reference) {\n    const item = document.createElement("span");\n    item.style.color = colors[reference.label] || "#ffffff";\n    item.textContent =\n        reference.label + ": " + reference.weight.toFixed(1) + " kg";\n    legend.appendChild(item);\n});\n\ndocument.addEventListener("click", function(event) {\n    if (\n        !event.target.closest(".hit") &&\n        !event.target.closest("#range")\n    ) hide();\n});\n\ndocument.addEventListener("keydown", function(event) {\n    if (event.key === "Escape") hide();\n});\n\nlet resizeTimer;\nwindow.addEventListener("resize", function() {\n    clearTimeout(resizeTimer);\n    resizeTimer = setTimeout(draw, 100);\n});\n\ndraw();\n</script>\n</body>\n</html>\n'
    components.html(template.replace('__DATA__', payload), height=440, scrolling=False)


def render_review_weight_standard_distribution(owner_id, first_filtered_checklists, second_filtered_checklists=None, second_filter_enabled=False):
    show_chart = st.checkbox('Show top-three horse-weight distribution and standard deviation', value=False, key=f'review_weight_standard_distribution_visible_{owner_id}')
    if not show_chart:
        return
    import math
    import statistics
    use_second = False
    if second_filter_enabled:
        use_second = st.checkbox('Use second-filter results for the top-three weight chart', value=False, key=f'review_weight_standard_distribution_second_{owner_id}')
    if use_second:
        records = second_filtered_checklists if second_filtered_checklists is not None else []
        scope = 'Second Filter'
    else:
        records = first_filtered_checklists
        scope = 'First Filter'
    weights = []
    excluded = 0
    non_top_three = 0
    for entry in records:
        finished_place = clean_text(entry.get('finished_place'))
        if not finished_place.isdecimal() or int(finished_place) not in (1, 2, 3):
            non_top_three += 1
            continue
        value = entry.get('horse_weight')
        if value is None or isinstance(value, bool):
            excluded += 1
            continue
        try:
            weight = float(value)
        except (TypeError, ValueError, OverflowError):
            excluded += 1
            continue
        if not math.isfinite(weight) or not 350.0 <= weight <= 650.0:
            excluded += 1
            continue
        weights.append(weight)
    st.markdown('### Horse-Weight Distribution — Top 3')
    count = len(weights)
    st.caption(f'{scope} · {count:,} valid top-three weight record(s) · {non_top_three:,} record(s) outside finishing positions 1, 2, or 3 excluded · {excluded:,} top-three weight(s) excluded because they are missing, invalid, or outside 350–650 kg inclusive. Uses all matching checklist records before pagination.')
    if not weights:
        st.info('No first-, second-, or third-place finishers with horse weights between 350 and 650 kg inclusive are available for these filters.')
        return
    mean_weight = statistics.mean(weights)
    standard_deviation = statistics.stdev(weights) if count >= 2 else None
    first_column, second_column = st.columns(2)
    first_column.metric('Mean Horse Weight (Top 3)', f'{mean_weight:,.1f} kg')
    second_column.metric('Standard Deviation (Top 3)', f'{standard_deviation:,.1f} kg' if standard_deviation is not None else 'N/A')
    minimum = min(weights)
    maximum = max(weights)
    minimum_column, maximum_column = st.columns(2)
    minimum_column.metric('Minimum Weight (Top 3)', f'{minimum:,.1f} kg')
    maximum_column.metric('Maximum Weight (Top 3)', f'{maximum:,.1f} kg')
    if standard_deviation is None:
        st.caption('At least two valid weight records are required to calculate sample standard deviation.')
    bin_count = 60
    lower_bound = 350.0
    upper_bound = 650.0
    bin_width = 5.0
    bin_counts = [0] * bin_count
    for weight in weights:
        index = int((weight - lower_bound) / bin_width)
        index = max(0, min(bin_count - 1, index))
        bin_counts[index] += 1
    bins = [{'from_weight': lower_bound + index * bin_width, 'to_weight': upper_bound if index == bin_count - 1 else lower_bound + (index + 1) * bin_width, 'count': bin_counts[index]} for index in range(bin_count)]
    reference_lines = [{'weight': mean_weight, 'reference': 'Mean'}]
    if standard_deviation is not None and standard_deviation > 0:
        reference_lines.extend([{'weight': mean_weight - standard_deviation, 'reference': 'Mean - 1 SD'}, {'weight': mean_weight + standard_deviation, 'reference': 'Mean + 1 SD'}])
    domain_minimum = 350.0
    domain_maximum = 650.0
    padding = 0.0
    x_scale = {'domain': [domain_minimum - padding, domain_maximum + padding], 'nice': False}
    spec = {'height': 240, 'background': '#111827', 'padding': {'left': 10, 'top': 10, 'right': 10, 'bottom': 10}, 'layer': [{'mark': {'type': 'bar', 'color': '#60A5FA', 'opacity': 0.85}, 'encoding': {'x': {'field': 'from_weight', 'type': 'quantitative', 'bin': 'binned', 'scale': x_scale, 'axis': {'title': 'Horse weight (kg)', 'tickCount': 4, 'format': '.0f'}}, 'x2': {'field': 'to_weight'}, 'y': {'field': 'count', 'type': 'quantitative', 'axis': {'title': 'Record count', 'tickCount': 4, 'tickMinStep': 1, 'format': ',.0f'}}, 'tooltip': [{'field': 'from_weight', 'type': 'quantitative', 'title': 'From (kg)', 'format': '.1f'}, {'field': 'to_weight', 'type': 'quantitative', 'title': 'To (kg)', 'format': '.1f'}, {'field': 'count', 'type': 'quantitative', 'title': 'Records', 'format': ',.0f'}]}}, {'data': {'values': reference_lines}, 'mark': {'type': 'rule', 'strokeWidth': 2}, 'encoding': {'x': {'field': 'weight', 'type': 'quantitative', 'scale': x_scale}, 'color': {'field': 'reference', 'type': 'nominal', 'scale': {'domain': ['Mean', 'Mean - 1 SD', 'Mean + 1 SD'], 'range': ['#FBBF24', '#F472B6', '#34D399']}, 'legend': {'title': None, 'orient': 'bottom', 'direction': 'horizontal', 'columns': 1, 'labelColor': '#F8FAFC'}}, 'tooltip': [{'field': 'reference', 'type': 'nominal', 'title': 'Reference'}, {'field': 'weight', 'type': 'quantitative', 'title': 'Weight (kg)', 'format': '.1f'}]}}], 'config': {'view': {'stroke': None}, 'axis': {'labelColor': '#F8FAFC', 'titleColor': '#F8FAFC', 'domainColor': '#64748B', 'tickColor': '#64748B', 'gridColor': '#334155', 'labelFontSize': 11, 'titleFontSize': 12}, 'legend': {'labelColor': '#F8FAFC', 'titleColor': '#F8FAFC', 'labelFontSize': 11}}}
    _render_touch_weight_histogram(pd.DataFrame(bins), spec=spec, width='stretch')
    if standard_deviation is not None:
        st.caption(f'Mean ± 1 sample SD: {mean_weight - standard_deviation:,.1f} to {mean_weight + standard_deviation:,.1f} kg. Each checklist is one observation, so a horse can appear more than once. The chart does not assume a normal distribution.')








# REVIEW_FILTER_HISTORY_SHARED_ROW_V1
def _review_filter_control_in_column(column, render_function, *args, **kwargs):
    with column:
        return render_function(*args, **kwargs)

# REVIEW_FILTER_ACTIONS_LABELED_GROUP_V1
# REVIEW_CLEAR_ALL_FILTERS_BLUE_BUTTON_V1
def _review_style_clear_all_filters_button(widget_key):
    import re

    key = str(widget_key)

    # Existing filter widget keys use letters, numbers, underscores,
    # and hyphens. Reject unexpected characters instead of interpolating
    # arbitrary content into CSS.
    if not re.fullmatch(r"[A-Za-z0-9_-]+", key):
        return

    selector = f'[class~="st-key-{key}"] button'

    css = """
<style>
__SELECTOR__ {
    background-color: #2563eb !important;
    border-color: #2563eb !important;
    color: #ffffff !important;
}
__SELECTOR__ p {
    color: #ffffff !important;
}
__SELECTOR__:hover:not(:disabled) {
    background-color: #1d4ed8 !important;
    border-color: #1d4ed8 !important;
    color: #ffffff !important;
}
__SELECTOR__:active:not(:disabled) {
    background-color: #1e40af !important;
    border-color: #1e40af !important;
}
__SELECTOR__:focus-visible {
    outline: 3px solid #93c5fd !important;
    outline-offset: 2px;
    box-shadow: none !important;
}
__SELECTOR__:disabled {
    opacity: 0.5;
}
</style>
""".replace("__SELECTOR__", selector)

    st.markdown(css, unsafe_allow_html=True)

@_current_review_filter_page
def render_checklist_review_page():
    owner_id = st.session_state.user_id
    _review_style_clear_all_filters_button(saved_filter_key(owner_id, 'reset_button'))
    _restore_review_update_filter_state(owner_id)
    initialize_filter_defaults(owner_id)
    initialize_second_filter_defaults(owner_id)
    _review_repair_collapsed_numeric_filters(owner_id)
    st.header('Checklist Review')
    _current_review_filter_place_panel()
    _rf_loader(owner_id, 'review')
    _review_show_numeric_filter_repair_notice(owner_id)
    checklists = _pw_review_checklists(owner_id, _bd_review_checklists(owner_id, get_user_checklists(owner_id), show_controls=False))
    horses = get_user_horses(owner_id)
    horse_owners = get_user_horse_owners(owner_id)
    jockeys = get_user_jockeys(owner_id)
    trainers = get_user_trainers(owner_id)
    breeding_farms = get_user_breeding_farms(owner_id)
    stallions = get_user_stallions(owner_id)
    venues = get_user_venues(owner_id)
    race_names = get_user_race_names(owner_id)
    criteria = get_user_criteria(owner_id)
    horse_options, horse_ids = make_options(horses, 'horse_name')
    horse_owner_options, horse_owner_ids = make_options(horse_owners, 'horse_owner_name')
    jockey_options, jockey_ids = make_options(jockeys, 'jockey_name')
    trainer_options, trainer_ids = make_options(trainers, 'trainer_name')
    breeding_farm_options, breeding_farm_ids = make_options(breeding_farms, 'breeding_farm_name')
    stallion_options, stallion_ids = make_options(stallions, 'stallion_name')
    venue_options, venue_ids = make_options(venues, 'venue_name')
    race_options, race_ids = make_options(race_names, 'race_name')
    if st.session_state.pop(saved_filter_key(owner_id, 'clear_title_on_next_run'), False):
        st.session_state[saved_filter_key(owner_id, 'new_title')] = ''
    saved_filter_message = st.session_state.pop(saved_filter_key(owner_id, 'save_message'), None)
    filter_import_message = st.session_state.pop(saved_filter_key(owner_id, 'import_message'), None)
    st.subheader('Saved Filters')
    if saved_filter_message:
        st.success(saved_filter_message)
    if filter_import_message:
        st.success(filter_import_message)
    saved_filters = get_saved_filters(owner_id)
    with st.expander('💾 Backup or Restore Saved Filters', expanded=False):
        st.caption('Download a JSON backup before deployment. After a deployment or local storage reset, upload the same JSON file to restore your saved filters.')
        backup_col1, backup_col2 = st.columns(2)
        with backup_col1:
            st.download_button(label='📥 Export Saved Filters Backup', data=build_saved_filters_backup_bytes(owner_id), file_name='horse_checklist_saved_filters_' + datetime.now().strftime('%Y%m%d_%H%M%S') + '.json', mime='application/json', width='stretch')
        with backup_col2:
            st.caption(f'{len(saved_filters)} saved filter(s) will be included in the backup.')
        st.markdown('---')
        st.write('Restore Saved Filters')
        uploaded_filter_backup = st.file_uploader('Upload saved filters backup JSON', type=['json'], key=saved_filter_key(owner_id, 'backup_import_file'))
        if st.button('Import Saved Filters Backup', key=saved_filter_key(owner_id, 'backup_import_button'), width='stretch'):
            if uploaded_filter_backup is None:
                st.error('Please select a JSON backup file first.')
            else:
                success, message, imported_count, skipped_count = import_saved_filters_backup(owner_id, uploaded_filter_backup)
                if success:
                    st.session_state[saved_filter_key(owner_id, 'import_message')] = f'{message} Imported: {imported_count}. Skipped duplicates or invalid entries: {skipped_count}.'
                    st.rerun()
                else:
                    st.error(message)
    with st.expander('💾 Load or Delete Saved Filters', expanded=False):
        if saved_filters:
            saved_filter_lookup = {saved_filter['id']: saved_filter for saved_filter in saved_filters}
            saved_filter_ids = list(saved_filter_lookup.keys())
            saved_filter_col1, saved_filter_col2 = st.columns([3, 1])
            with saved_filter_col1:
                selected_saved_filter_id = st.selectbox('Select a saved filter', saved_filter_ids, format_func=lambda filter_id: saved_filter_lookup[filter_id]['title'] + ' — saved ' + saved_filter_lookup[filter_id]['created_at'], key=saved_filter_key(owner_id, 'selected_id'))
            with saved_filter_col2:
                st.write('')
                st.write('')
                if st.button('Load Saved Filter', key=saved_filter_key(owner_id, 'load_button'), width='stretch'):
                    selected_saved_filter = saved_filter_lookup[selected_saved_filter_id]
                    apply_saved_filter_to_session(owner_id, selected_saved_filter['filter_data'], selected_saved_filter['title'])
                    st.session_state.pop('selected_review_checklist_id', None)
                    st.rerun()
            delete_filter_col1, delete_filter_col2 = st.columns([3, 1])
            with delete_filter_col1:
                st.caption('Load a filter, then change any conditions in Search and Filter Checklists.')
            with delete_filter_col2:
                if st.button('Delete Saved Filter', key=saved_filter_key(owner_id, 'delete_button'), type='secondary', width='stretch'):
                    success, message = delete_saved_filter(selected_saved_filter_id, owner_id)
                    if success:
                        st.success(message)
                        st.rerun()
                    else:
                        st.error(message)
        else:
            st.info('No saved filters yet.')
    with st.container(border=True):
        st.markdown('#### Filter Actions')
        _review_filter_action_columns = st.columns([1, 3])
        with _review_filter_action_columns[0]:
            st.markdown('##### Current Filters')
        with _review_filter_action_columns[1]:
            st.markdown('##### Filter History')
    with st.expander('🔍 Search and Filter Checklists', expanded=True):
        reset_col1, reset_col2 = st.columns([3, 1])
        with reset_col1:
            active_filter_title = clean_text(st.session_state.get(saved_filter_key(owner_id, 'active_filter_title'), ''))
            if active_filter_title:
                st.caption(f'Loaded saved filter: {active_filter_title}. The fields below contain its conditions and can be changed.')
            else:
                st.caption('Set filter conditions below. Changes are applied immediately.')
        with reset_col2:
            if _review_filter_control_in_column(_review_filter_action_columns[0], st.button, 'Clear All Filters', key=saved_filter_key(owner_id, 'reset_button'), type='secondary', width='stretch'):
                reset_filter_values(owner_id)
                reset_second_filter_values(owner_id)
                _cv_reset_review_view(owner_id)
                st.session_state[filter_load_version_key(owner_id)] += 1
                st.session_state[second_filter_load_version_key(owner_id)] += 1
                st.session_state[second_filter_key(owner_id, 'enabled')] = False
                st.session_state.pop('selected_review_checklist_id', None)
                st.rerun()
        left_col, right_col = st.columns(2)
        with left_col:
            selected_horse_id = render_filter_selectbox('Filter by Horse', owner_id, 'horse_id', horse_ids, horse_options)
            selected_horse_owner_id = render_filter_selectbox('Filter by Horse Owner', owner_id, 'horse_owner_id', horse_owner_ids, horse_owner_options)
            selected_jockey_id = render_filter_selectbox('Filter by Jockey', owner_id, 'jockey_id', jockey_ids, jockey_options)
            selected_previous_jockey_id = render_filter_selectbox('Filter by Previous Jockey', owner_id, 'previous_jockey_id', jockey_ids, jockey_options)
            selected_trainer_id = render_filter_selectbox('Filter by Trainer', owner_id, 'trainer_id', trainer_ids, trainer_options)
            selected_breeding_farm_id = render_filter_selectbox('Filter by Breeding Farm', owner_id, 'breeding_farm_id', breeding_farm_ids, breeding_farm_options)
            selected_stallion_id = render_filter_selectbox('Filter by Stallion', owner_id, 'stallion_id', stallion_ids, stallion_options)
            selected_broodmare_sire_id = render_filter_selectbox('Filter by Broodmare Sire', owner_id, 'broodmare_sire_id', stallion_ids, stallion_options)
            selected_venue_ids = st.multiselect('Filter by Venues', venue_ids[1:], format_func=lambda venue_id: venue_options[venue_ids.index(venue_id)], help='Select multiple venues, for example 東京 and 中山.', key=saved_filter_key(owner_id, 'venue_ids'))
            selected_previous_venue_id = render_filter_selectbox('Filter by Previous Venue', owner_id, 'previous_venue_id', venue_ids, venue_options)
            selected_race_name_id = render_filter_selectbox('Filter by Race Name', owner_id, 'race_name_id', race_ids, race_options)
            rf_first_class_id = render_filter_selectbox('Filter by Race Class', owner_id, 'race_class_id', *_rf_class_options(owner_id))
            br_first_region_id = render_filter_selectbox('Filter by Breeding Region (産地)', owner_id, 'breeding_region_id', *_br_filter_options(owner_id))
            filter_memo_keyword = st.text_input('Memo or text contains keyword', key=saved_filter_key(owner_id, 'memo_keyword'))
            filter_program_number = _review_stable_numeric_filter_input(st.number_input, owner_id, 'Filter by Program Number', min_value=0, max_value=12, step=1, help='0 = all', key=saved_filter_key(owner_id, 'program_number'))
            filter_number_of_horses = _review_stable_numeric_filter_input(st.number_input, owner_id, 'Filter by Number of Horses', min_value=0, max_value=18, step=1, help='0 = all', key=saved_filter_key(owner_id, 'number_of_horses'))
            filter_odds_from = _review_stable_numeric_filter_input(st.number_input, owner_id, 'From Odds', min_value=0.0, max_value=999.9, step=0.1, key=saved_filter_key(owner_id, 'odds_from'))
            filter_odds_to = _review_stable_numeric_filter_input(st.number_input, owner_id, 'To Odds', min_value=0.0, max_value=999.9, step=0.1, key=saved_filter_key(owner_id, 'odds_to'))
            _rs_range_slider(owner_id, 'Odds range slider', saved_filter_key(owner_id, 'odds_from'), saved_filter_key(owner_id, 'odds_to'), 'odds')
            filter_prize_from = _review_stable_numeric_filter_input(st.number_input, owner_id, 'From Prize (¥)', min_value=0.0, max_value=2000000000.0, step=1000.0, key=saved_filter_key(owner_id, 'prize_from'))
            filter_prize_to = _review_stable_numeric_filter_input(st.number_input, owner_id, 'To Prize (¥)', min_value=0.0, max_value=2000000000.0, step=1000.0, key=saved_filter_key(owner_id, 'prize_to'))
            _rs_range_slider(owner_id, 'Prize range slider (¥)', saved_filter_key(owner_id, 'prize_from'), saved_filter_key(owner_id, 'prize_to'), 'prize')
            _bd_review_filter_controls(owner_id)
            _pw_review_filter_controls(owner_id)
        with right_col:
            filter_criteria = st.multiselect('Filter by Criteria', [criterion['criteria_name'] for criterion in criteria], key=saved_filter_key(owner_id, 'criteria'))
            criteria_mode = st.radio('Criteria match mode', ['AND', 'OR', 'NOT matched by criteria'], horizontal=True, key=saved_filter_key(owner_id, 'criteria_mode'))
            with st.container(key='bd_side_first_distance'):
                _bd_side_by_side_css()
                _bd_columns_first_distance = st.columns(2)
                with _bd_columns_first_distance[0]:
                    st.checkbox('Apply Distance Filter', key=saved_filter_key(owner_id, 'enable_distance_filter'))
                with _bd_columns_first_distance[1]:
                    _bd_exact_checkbox(owner_id, 'first_distance')
            filter_distance_from = _review_stable_numeric_filter_input(st.number_input, owner_id, 'From Distance (meters)', min_value=0, max_value=5000, step=100, key=saved_filter_key(owner_id, 'distance_from'), disabled=not st.session_state.get(saved_filter_key(owner_id, 'enable_distance_filter'), False))
            filter_distance_to = _review_stable_numeric_filter_input(st.number_input, owner_id, 'To Distance (meters)', min_value=0, max_value=5000, step=100, key=saved_filter_key(owner_id, 'distance_to'), disabled=(not st.session_state.get(saved_filter_key(owner_id, 'enable_distance_filter'), False)) or _bd_exact_checked(owner_id, 'first_distance'))
            filter_distance_to = _bd_exact_value(owner_id, 'first_distance', filter_distance_from, filter_distance_to)
            with st.container(key='bd_side_first_previous_distance'):
                _bd_side_by_side_css()
                _bd_columns_first_previous_distance = st.columns(2)
                with _bd_columns_first_previous_distance[0]:
                    st.checkbox('Apply Previous Distance Filter', key=saved_filter_key(owner_id, 'enable_previous_distance_filter'))
                with _bd_columns_first_previous_distance[1]:
                    _bd_exact_checkbox(owner_id, 'first_previous_distance')
            filter_previous_distance_from = _review_stable_numeric_filter_input(st.number_input, owner_id, 'From Previous Distance (meters)', min_value=0, max_value=5000, step=100, help='0 includes records with no previous distance. Use 1 or more to require a previous distance.', key=saved_filter_key(owner_id, 'previous_distance_from'), disabled=not st.session_state.get(saved_filter_key(owner_id, 'enable_previous_distance_filter'), False))
            filter_previous_distance_to = _review_stable_numeric_filter_input(st.number_input, owner_id, 'To Previous Distance (meters)', min_value=0, max_value=5000, step=100, key=saved_filter_key(owner_id, 'previous_distance_to'), disabled=(not st.session_state.get(saved_filter_key(owner_id, 'enable_previous_distance_filter'), False)) or _bd_exact_checked(owner_id, 'first_previous_distance'))
            filter_previous_distance_to = _bd_exact_value(owner_id, 'first_previous_distance', filter_previous_distance_from, filter_previous_distance_to)
            st.checkbox('Apply Days Since Last Race Filter', key=saved_filter_key(owner_id, 'enable_interval_days_filter'))
            filter_interval_days_from = _review_stable_numeric_filter_input(st.number_input, owner_id, 'From Days Since Last Race', min_value=0, max_value=9999, step=1, help='0 includes records with no previous race date. Use 1 or more to require a calculated interval.', key=saved_filter_key(owner_id, 'interval_days_from'), disabled=not st.session_state.get(saved_filter_key(owner_id, 'enable_interval_days_filter'), False))
            filter_interval_days_to = _review_stable_numeric_filter_input(st.number_input, owner_id, 'To Days Since Last Race', min_value=0, max_value=9999, step=1, key=saved_filter_key(owner_id, 'interval_days_to'), disabled=not st.session_state.get(saved_filter_key(owner_id, 'enable_interval_days_filter'), False))
            _rs_range_slider(owner_id, 'Days Since Last Race range slider', saved_filter_key(owner_id, 'interval_days_from'), saved_filter_key(owner_id, 'interval_days_to'), 'interval_days', disabled=not st.session_state.get(saved_filter_key(owner_id, 'enable_interval_days_filter'), False))
            with st.container(key='bd_side_first_weight_change'):
                _bd_side_by_side_css()
                _bd_columns_first_weight_change = st.columns(2)
                with _bd_columns_first_weight_change[0]:
                    filter_enable_weight_change_filter = st.checkbox('Apply Weight Change Filter', key=saved_filter_key(owner_id, 'enable_weight_change_filter'), help='Check to apply the From/To weight-change range. Unchecked means weight change is ignored.')
                with _bd_columns_first_weight_change[1]:
                    _bd_exact_checkbox(owner_id, 'first_weight_change')
            filter_weight_change_from = _review_stable_numeric_filter_input(st.number_input, owner_id, 'From Weight Change (kg)', min_value=-999.9, max_value=999.9, step=0.1, help='Negative values represent weight loss. Positive values are entered without a + sign.', key=saved_filter_key(owner_id, 'weight_change_from'), disabled=not filter_enable_weight_change_filter)
            filter_weight_change_to = _review_stable_numeric_filter_input(st.number_input, owner_id, 'To Weight Change (kg)', min_value=-999.9, max_value=999.9, step=0.1, key=saved_filter_key(owner_id, 'weight_change_to'), disabled=(not filter_enable_weight_change_filter) or _bd_exact_checked(owner_id, 'first_weight_change'))
            filter_weight_change_to = _bd_exact_value(owner_id, 'first_weight_change', filter_weight_change_from, filter_weight_change_to)
            filter_date_from = st.date_input('From Date', key=saved_filter_key(owner_id, 'date_from'))
            filter_date_to = st.date_input('To Date', key=saved_filter_key(owner_id, 'date_to'))
            filter_places = st.multiselect('Filter by Finished Place (着順)', [str(i) for i in range(1, 19)], help='Example: Select 1, 2, 3 for top-three results.', key=saved_filter_key(owner_id, 'places'))
            exclude_finished_places = st.multiselect('Exclude Finished Place (着順)', [str(i) for i in range(1, 19)], help='Example: Select 1, 2, 3 to show all results except first-, second-, and third-place horses.', key=saved_filter_key(owner_id, 'exclude_places'))
            with st.container(key='bd_side_first_bracket'):
                _bd_side_by_side_css()
                _bd_columns_first_bracket = st.columns(2)
                with _bd_columns_first_bracket[0]:
                    enable_bracket_filter = st.checkbox('Enable Bracket Number filter', key=saved_filter_key(owner_id, 'enable_bracket_filter'))
                with _bd_columns_first_bracket[1]:
                    _bd_exact_checkbox(owner_id, 'first_bracket')
            filter_bracket_from = _review_stable_numeric_filter_input(st.number_input, owner_id, 'From Bracket Number (枠番)', min_value=1, max_value=8, step=1, key=saved_filter_key(owner_id, 'bracket_from'))
            filter_bracket_to = _review_stable_numeric_filter_input(st.number_input, owner_id, 'To Bracket Number (枠番)', min_value=1, max_value=8, step=1, key=saved_filter_key(owner_id, 'bracket_to'), disabled=_bd_exact_checked(owner_id, 'first_bracket'))
            filter_bracket_to = _bd_exact_value(owner_id, 'first_bracket', filter_bracket_from, filter_bracket_to)
            with st.container(key='bd_side_first_horse'):
                _bd_side_by_side_css()
                _bd_columns_first_horse = st.columns(2)
                with _bd_columns_first_horse[0]:
                    enable_horse_filter = st.checkbox('Enable Horse Number filter', key=saved_filter_key(owner_id, 'enable_horse_filter'))
                with _bd_columns_first_horse[1]:
                    _bd_exact_checkbox(owner_id, 'first_horse')
            filter_horse_from = _review_stable_numeric_filter_input(st.number_input, owner_id, 'From Horse Number (馬番)', min_value=1, max_value=18, step=1, key=saved_filter_key(owner_id, 'horse_from'))
            filter_horse_to = _review_stable_numeric_filter_input(st.number_input, owner_id, 'To Horse Number (馬番)', min_value=1, max_value=18, step=1, key=saved_filter_key(owner_id, 'horse_to'), disabled=_bd_exact_checked(owner_id, 'first_horse'))
            filter_horse_to = _bd_exact_value(owner_id, 'first_horse', filter_horse_from, filter_horse_to)
            with st.container(key='bd_side_first_weight'):
                _bd_side_by_side_css()
                _bd_columns_first_weight = st.columns(2)
                with _bd_columns_first_weight[0]:
                    enable_weight_filter = st.checkbox('Enable Horse Weight filter', key=saved_filter_key(owner_id, 'enable_weight_filter'))
                with _bd_columns_first_weight[1]:
                    _bd_exact_checkbox(owner_id, 'first_weight')
            filter_weight_from = _review_stable_numeric_filter_input(st.number_input, owner_id, 'From Horse Weight (kg)', min_value=0.0, max_value=999.9, step=0.1, key=saved_filter_key(owner_id, 'weight_from'))
            filter_weight_to = _review_stable_numeric_filter_input(st.number_input, owner_id, 'To Horse Weight (kg)', min_value=0.0, max_value=999.9, step=0.1, key=saved_filter_key(owner_id, 'weight_to'), disabled=_bd_exact_checked(owner_id, 'first_weight'))
            filter_weight_to = _bd_exact_value(owner_id, 'first_weight', filter_weight_from, filter_weight_to)
            _rs_range_slider(owner_id, 'Horse Weight range slider (kg)', saved_filter_key(owner_id, 'weight_from'), saved_filter_key(owner_id, 'weight_to'), 'weight', exact_name='first_weight')
        filter_save_col1, filter_save_col2 = st.columns([3, 1])
        with filter_save_col1:
            saved_filter_title = st.text_input('Save current filter with title', placeholder='Example: Tokyo 1600m, -6kg to 2kg, 21-35 days interval', key=saved_filter_key(owner_id, 'new_title'))
        with filter_save_col2:
            st.write('')
            st.write('')
            if st.button('Save Current Filter', key=saved_filter_key(owner_id, 'save_button'), width='stretch'):
                success, message = save_filter(owner_id, saved_filter_title, collect_current_filter_data(owner_id))
                if success:
                    st.session_state[saved_filter_key(owner_id, 'save_message')] = message
                    st.session_state[saved_filter_key(owner_id, 'clear_title_on_next_run')] = True
                    st.rerun()
                else:
                    st.error(message)
    selected_filters = {'horse_id': selected_horse_id, 'horse_owner_id': selected_horse_owner_id, 'jockey_id': selected_jockey_id, 'previous_jockey_id': selected_previous_jockey_id, 'trainer_id': selected_trainer_id, 'breeding_farm_id': selected_breeding_farm_id, 'stallion_id': selected_stallion_id, 'broodmare_sire_id': selected_broodmare_sire_id, 'previous_venue_id': selected_previous_venue_id, 'race_name_id': selected_race_name_id, 'race_class_id': rf_first_class_id, 'breeding_region_id': br_first_region_id}
    first_filtered_checklists = filter_checklists(checklists=checklists, selected_filters=selected_filters, selected_venue_ids=selected_venue_ids, criteria_filters=filter_criteria, criteria_mode=criteria_mode, distance_from=filter_distance_from, distance_to=filter_distance_to, previous_distance_from=filter_previous_distance_from, previous_distance_to=filter_previous_distance_to, interval_days_from=filter_interval_days_from, interval_days_to=filter_interval_days_to, enable_weight_change_filter=filter_enable_weight_change_filter, weight_change_from=filter_weight_change_from, weight_change_to=filter_weight_change_to, date_from=filter_date_from, date_to=filter_date_to, memo_keyword=filter_memo_keyword, program_number=filter_program_number, number_of_horses=filter_number_of_horses, finished_places=filter_places, exclude_finished_places=exclude_finished_places, odds_from=filter_odds_from, odds_to=filter_odds_to, prize_from=filter_prize_from, prize_to=filter_prize_to, enable_bracket_filter=enable_bracket_filter, bracket_from=filter_bracket_from, bracket_to=filter_bracket_to, enable_horse_filter=enable_horse_filter, horse_from=filter_horse_from, horse_to=filter_horse_to, enable_weight_filter=enable_weight_filter, weight_from=filter_weight_from, weight_to=filter_weight_to, enable_distance_filter=st.session_state.get(saved_filter_key(owner_id, 'enable_distance_filter'), False), enable_previous_distance_filter=st.session_state.get(saved_filter_key(owner_id, 'enable_previous_distance_filter'), False), enable_interval_days_filter=st.session_state.get(saved_filter_key(owner_id, 'enable_interval_days_filter'), False))
    st.caption(f'First filter results: {len(first_filtered_checklists)} checklist(s)')
    with st.expander('🔎 Second Filter (Dominance Only — First Results Stay Visible)', expanded=False):
        second_filtered_checklists, second_filter_enabled = render_second_filter_section(owner_id=owner_id, first_filtered_checklists=first_filtered_checklists, horse_ids=horse_ids, horse_options=horse_options, horse_owner_ids=horse_owner_ids, horse_owner_options=horse_owner_options, jockey_ids=jockey_ids, jockey_options=jockey_options, trainer_ids=trainer_ids, trainer_options=trainer_options, breeding_farm_ids=breeding_farm_ids, breeding_farm_options=breeding_farm_options, stallion_ids=stallion_ids, stallion_options=stallion_options, venue_ids=venue_ids, venue_options=venue_options, race_ids=race_ids, race_options=race_options, criteria=criteria)
    if second_filter_enabled:
        first_filter_total = len(first_filtered_checklists)
        second_filter_total = len(second_filtered_checklists)
        dominance_percentage = second_filter_total / first_filter_total * 100 if first_filter_total > 0 else 0.0
        st.subheader('Second Filter Dominance')
        dominance_col1, dominance_col2, dominance_col3 = st.columns(3)
        dominance_col1.metric('First Filter Results', first_filter_total)
        dominance_col2.metric('Second Filter Results', second_filter_total)
        dominance_col3.metric('Dominance in First Filter', f'{dominance_percentage:.1f}%')
        st.caption(f'The second filter matches {second_filter_total} out of {first_filter_total} first-filter result(s): {dominance_percentage:.1f}%. The results list below still shows all first-filter results.')
    render_review_stacked_count_charts(owner_id=owner_id, first_filtered_checklists=first_filtered_checklists, second_filtered_checklists=second_filtered_checklists, second_filter_enabled=second_filter_enabled)
    _jp_render(owner_id, first_filtered_checklists, second_filtered_checklists, second_filter_enabled)
    _pc_render(owner_id, first_filtered_checklists, second_filtered_checklists, second_filter_enabled, "trainer")
    _pc_render(owner_id, first_filtered_checklists, second_filtered_checklists, second_filter_enabled, "stallion")
    _review_filter_control_in_column(_review_filter_action_columns[1], render_review_filter_history, owner_id)
    render_review_weight_standard_distribution(owner_id=owner_id, first_filtered_checklists=first_filtered_checklists, second_filtered_checklists=second_filtered_checklists, second_filter_enabled=second_filter_enabled)
    _hm_render(owner_id, first_filtered_checklists, second_filtered_checklists, second_filter_enabled)
    _hm_venue(owner_id, first_filtered_checklists, second_filtered_checklists, second_filter_enabled)
    _crp_render_trend(owner_id, first_filtered_checklists, second_filtered_checklists, second_filter_enabled)
    _ct_render(owner_id, first_filtered_checklists, second_filtered_checklists, second_filter_enabled)
    _ct_render_venue(owner_id, first_filtered_checklists, second_filtered_checklists, second_filter_enabled)
    _hb_render(owner_id, first_filtered_checklists, second_filtered_checklists, second_filter_enabled)
    _mx_render(owner_id, first_filtered_checklists, second_filtered_checklists, second_filter_enabled)
    _jv_render(owner_id, first_filtered_checklists, second_filtered_checklists, second_filter_enabled)
    review_metrics = calculate_review_metrics(first_filtered_checklists)
    st.subheader('Review Summary')

    def _summary_latest_top_three_date(entries):
        latest_date = None
        for entry in entries:
            finished_place = clean_text(entry.get('finished_place'))
            if not finished_place.isdecimal():
                continue
            if int(finished_place) not in (1, 2, 3):
                continue
            race_date = parse_race_date(entry.get('date_of_race'))
            if race_date is None:
                continue
            if latest_date is None or race_date > latest_date:
                latest_date = race_date
        return latest_date

    def _summary_render_top_three_recency(entries, scope):
        from datetime import date as _recency_date
        today = _recency_date.today()
        latest_date = _summary_latest_top_three_date(entries)
        latest_date_column, latest_age_column = st.columns(2)
        with latest_date_column:
            st.metric(label=f'{scope}: Latest Top-3 Matched Date', value=latest_date.isoformat() if latest_date is not None else 'N/A')
        with latest_age_column:
            if latest_date is None:
                age_text = 'N/A'
            else:
                days_since = (today - latest_date).days
                age_text = f'{days_since:,} day(s)' if days_since >= 0 else 'Future date'
            st.metric(label=f'{scope}: Days Since Latest Top-3 Match', value=age_text)
        if latest_date is None:
            st.caption(f'{scope}: No matching first-, second-, or third-place finish has a valid race date.')
        elif latest_date > today:
            st.warning(f'{scope}: The latest top-three result is dated in the future. Check its race date or finishing position.')
    _summary_render_top_three_recency(first_filtered_checklists, 'First Filter')
    if second_filter_enabled:
        _summary_render_top_three_recency(second_filtered_checklists if second_filtered_checklists is not None else [], 'Second Filter')
    summary_col1, summary_col2, summary_col3, summary_col4 = st.columns(4)
    summary_col1.metric('Total Results', review_metrics['total'])
    summary_col2.metric('Average Odds (Top 3)', f"{review_metrics['average_top_3_odds']:.1f}" if review_metrics['average_top_3_odds'] is not None else 'N/A')
    summary_col3.metric('Top 3 Rate', f"{review_metrics['top_3_rate']:.1f}%" if review_metrics['top_3_rate'] is not None else 'N/A')
    summary_col4.metric('Win Rate', f"{review_metrics['win_rate']:.1f}%" if review_metrics['win_rate'] is not None else 'N/A')
    weight_summary_col1, summary_col5, distance_summary_col, interval_summary_col = st.columns(4)
    summary_col5.metric('Average Prize (Top 3)', format_yen(review_metrics['average_top_3_prize']))
    weight_summary_col1.metric('Average Weight (Top 3)', f"{review_metrics['average_top_3_weight']:.1f} kg" if review_metrics['average_top_3_weight'] is not None else 'N/A')
    distance_summary_col.metric('Average Distance (Top 3)', f"{review_metrics['average_top_3_distance']:.1f} m" if review_metrics['average_top_3_distance'] is not None else 'N/A')
    interval_summary_col.metric('Average Days Since Last Race (Top 3)', f"{review_metrics['average_top_3_interval_days']:.1f} days" if review_metrics['average_top_3_interval_days'] is not None else 'N/A')
    st.subheader('Filtered Checklists')
    if first_filtered_checklists:
        st.download_button(label='📥 Download Filtered Results CSV', data=build_csv_download_bytes(first_filtered_checklists, criteria), file_name='horse_checklist_filtered_' + datetime.now().strftime('%Y%m%d_%H%M%S') + '.csv', mime='text/csv')
        total_results = len(first_filtered_checklists)
        display_col1, display_col2 = st.columns([2, 2])
        with display_col1:
            page_size_options = [25, 50, 100, 200, 'Show all']
            saved_page_size = st.session_state.get(saved_filter_key(owner_id, 'page_size'), 50)
            if saved_page_size not in page_size_options:
                saved_page_size = 50
            _rpf_page_size_key = saved_filter_key(owner_id, 'page_size_selector')
            if _rpf_page_size_key in st.session_state and st.session_state[_rpf_page_size_key] not in page_size_options:
                st.session_state[_rpf_page_size_key] = saved_page_size
            selected_page_size = _review_page_size_without_duplicate_default(st.selectbox, 'Results per page', page_size_options, index=page_size_options.index(saved_page_size), key=saved_filter_key(owner_id, 'page_size_selector'))
            if selected_page_size not in page_size_options:
                selected_page_size = saved_page_size
        if selected_page_size == 'Show all':
            page_size = total_results
        else:
            page_size = int(selected_page_size)
        total_pages = max(1, (total_results + page_size - 1) // page_size)
        with display_col2:
            _hcfp_prepare_state(owner_id, total_pages)
            current_page = _review_stable_numeric_filter_input(_hcfp_number_input, owner_id, 'Page', min_value=1, max_value=total_pages, value=min(int(st.session_state.get(saved_filter_key(owner_id, 'page_number'), 1)), total_pages), step=1, key=saved_filter_key(owner_id, 'page_number_input'))
            current_page = _hcfp_resolve_page(current_page, owner_id, total_pages)
        st.session_state[saved_filter_key(owner_id, 'page_size')] = selected_page_size
        st.session_state[saved_filter_key(owner_id, 'page_number')] = current_page
        paginated_checklists = get_paginated_items(first_filtered_checklists, current_page, page_size)
        first_item_number = (current_page - 1) * page_size + 1
        last_item_number = min(current_page * page_size, total_results)
        st.caption(f'Showing {first_item_number}-{last_item_number} of {total_results} filtered checklist(s). Summary metrics above are calculated from all filtered results.')
        _show_results_table = st.checkbox('Show filtered results table', value=False, key=f'review_results_table_visible_{owner_id}', help='Turn this on to display the results table. Leaving it off makes Checklist Review faster. Filters, charts, downloads and editing still work.')
        if _show_results_table:
            summary_df = build_summary_dataframe(paginated_checklists)
            _crp_review_table(summary_df, width='stretch', hide_index=True, height=480)
        checklist_lookup = {entry['id']: entry for entry in paginated_checklists}
        if checklist_lookup:
            selected_review_checklist_id = st.selectbox('Select checklist on this page to edit', list(checklist_lookup.keys()), format_func=lambda checklist_id: f"#{checklist_id} | {checklist_lookup[checklist_id].get('date_of_race') or ''} | {checklist_lookup[checklist_id].get('horse_name') or ''} | {checklist_lookup[checklist_id].get('horse_owner_name') or ''} | {checklist_lookup[checklist_id].get('venue_name') or ''}", key='selected_review_checklist_id')
            selected_entry = checklist_lookup.get(selected_review_checklist_id)
            if selected_entry:
                with st.expander(f"Edit Checklist #{selected_entry['id']}", expanded=False):
                    render_checklist_editor(entry=selected_entry, owner_id=owner_id, horses=horses, horse_owners=horse_owners, jockeys=jockeys, trainers=trainers, breeding_farms=breeding_farms, stallions=stallions, venues=venues, race_names=race_names, criteria=criteria)
    else:
        st.info('No checklists match the current filters.')














# -------------------------------------------------
# Account settings
# -------------------------------------------------
def render_account_settings_page():
    owner_id = st.session_state.user_id

    st.header("Account Settings")
    st.subheader("Change Password")

    st.caption(
        "Enter your current password and a new password. Your password is "
        "stored securely as a bcrypt hash."
    )

    with st.form("change_password_form", clear_on_submit=True):
        current_password = st.text_input(
            "Current Password",
            type="password",
        )

        new_password = st.text_input(
            "New Password",
            type="password",
        )

        confirm_new_password = st.text_input(
            "Confirm New Password",
            type="password",
        )

        change_password_clicked = st.form_submit_button("Change Password")

    if change_password_clicked:
        if not current_password or not new_password or not confirm_new_password:
            st.error("Please complete all password fields.")
        elif new_password != confirm_new_password:
            st.error("New password and confirmation do not match.")
        else:
            success, message = change_user_password(
                owner_id,
                current_password,
                new_password,
            )

            if success:
                st.success(message)
            else:
                st.error(message)


# -------------------------------------------------
# App routing
# -------------------------------------------------
# PERSISTENT_LOGIN_DATABASE_TOKEN_V1
def _persistent_login_initialize():
    conn = get_db_connection()

    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS persistent_login_tokens (
                token_hash TEXT PRIMARY KEY,
                owner_id INTEGER NOT NULL,
                password_version TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(owner_id) REFERENCES users(id)
            )
            """
        )
        conn.commit()
    finally:
        conn.close()


def _persistent_login_digest(value):
    import hashlib

    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _persistent_login_component():
    from pathlib import Path
    import streamlit.components.v1 as components

    return components.declare_component(
        "horse_checklist_persistent_login_v1",
        path=str(
            Path(__file__).resolve().parent
            / "_persistent_login_component"
        ),
    )


def _persistent_login_cookie_name():
    # Different local application directories get different cookie names.
    from pathlib import Path

    application_id = _persistent_login_digest(
        str(Path(__file__).resolve())
    )[:12]

    return f"horse_checklist_login_{application_id}"


def _persistent_login_revoke(token):
    if not token:
        return

    conn = get_db_connection()

    try:
        conn.execute(
            """
            DELETE FROM persistent_login_tokens
            WHERE token_hash = ?
            """,
            (_persistent_login_digest(token),),
        )
        conn.commit()
    finally:
        conn.close()


def _persistent_login_lookup(token):
    if not isinstance(token, str) or not 40 <= len(token) <= 128:
        return None

    conn = get_db_connection()

    try:
        row = conn.execute(
            """
            SELECT
                users.id,
                users.display_name,
                users.password,
                persistent_login_tokens.password_version
            FROM persistent_login_tokens
            JOIN users
                ON users.id = persistent_login_tokens.owner_id
            WHERE persistent_login_tokens.token_hash = ?
            """,
            (_persistent_login_digest(token),),
        ).fetchone()

        if row is None:
            return None

        if (
            _persistent_login_digest(row["password"])
            != row["password_version"]
        ):
            conn.execute(
                """
                DELETE FROM persistent_login_tokens
                WHERE token_hash = ?
                """,
                (_persistent_login_digest(token),),
            )
            conn.commit()
            return None

        return {
            "id": row["id"],
            "display_name": row["display_name"],
        }
    finally:
        conn.close()


def _persistent_login_issue(owner_id):
    import secrets

    _persistent_login_initialize()

    old_token = st.session_state.get("_persistent_login_token")
    _persistent_login_revoke(old_token)

    token = secrets.token_urlsafe(48)
    conn = get_db_connection()

    try:
        user = conn.execute(
            "SELECT password FROM users WHERE id = ?",
            (owner_id,),
        ).fetchone()

        if user is None:
            raise ValueError("The user account no longer exists.")

        conn.execute(
            """
            INSERT INTO persistent_login_tokens (
                token_hash,
                owner_id,
                password_version
            )
            VALUES (?, ?, ?)
            """,
            (
                _persistent_login_digest(token),
                owner_id,
                _persistent_login_digest(user["password"]),
            ),
        )
        conn.commit()
    finally:
        conn.close()

    st.session_state["_persistent_login_token"] = token
    st.session_state["_persistent_login_pending"] = {
        "operation": "set",
        "token": token,
        "request_id": secrets.token_hex(16),
    }


def _persistent_login_logout():
    import secrets

    _persistent_login_revoke(
        st.session_state.get("_persistent_login_token")
    )

    st.session_state.clear()

    st.session_state["_persistent_login_pending"] = {
        "operation": "delete",
        "token": "",
        "request_id": secrets.token_hex(16),
    }


def _persistent_login_bootstrap():
    import secrets

    _persistent_login_initialize()

    if "_persistent_login_read_request" not in st.session_state:
        st.session_state["_persistent_login_read_request"] = (
            secrets.token_hex(16)
        )

    pending = st.session_state.get("_persistent_login_pending")

    request = pending or {
        "operation": "read",
        "token": "",
        "request_id": st.session_state[
            "_persistent_login_read_request"
        ],
    }

    component = _persistent_login_component()

    result = component(
        cookie_name=_persistent_login_cookie_name(),
        operation=request["operation"],
        token=request["token"],
        request_id=request["request_id"],
        key="_persistent_login_cookie_bridge",
        default=None,
    )

    # Wait for the browser's acknowledgement rather than restoring login
    # from a stale component return value.
    if (
        not isinstance(result, dict)
        or result.get("request_id") != request["request_id"]
    ):
        st.info("Restoring login session…")
        st.stop()

    if result.get("error"):
        st.warning(
            "Persistent login storage is unavailable in this browser. "
            "Your current login can still be used, but another login "
            "may be required after a reload."
        )

    if pending:
        st.session_state.pop("_persistent_login_pending", None)

        if pending["operation"] == "delete":
            st.session_state["logged_in"] = False
            st.session_state.pop("_persistent_login_token", None)
            return

        # A successfully authenticated user can keep using the current
        # session even if the browser refuses persistent cookie storage.
        token = pending["token"]
    else:
        token = (
            st.session_state.get("_persistent_login_token")
            or result.get("token", "")
        )

    user = _persistent_login_lookup(token)

    if user is None:
        st.session_state["logged_in"] = False
        st.session_state.pop("user_id", None)
        st.session_state.pop("display_name", None)
        st.session_state.pop("_persistent_login_token", None)
        return

    st.session_state["logged_in"] = True
    st.session_state["user_id"] = user["id"]
    st.session_state["display_name"] = user["display_name"]
    st.session_state["_persistent_login_token"] = token

def render_login_page():
    st.title('Horse Checklist App')
    login_tab, register_tab = st.tabs(['Login', 'Register'])
    with login_tab:
        with st.form('login_form'):
            username = st.text_input('Username')
            password = st.text_input('Password', type='password')
            login_clicked = st.form_submit_button('Login')
        if login_clicked:
            success, display_name, user_id = login_user(username, password)
            if success:
                st.session_state.logged_in = True
                st.session_state.display_name = display_name
                st.session_state.user_id = user_id
                st.session_state['app_navigation_page'] = 'Checklist Review'
                _persistent_login_issue(user_id)
                st.rerun()
            else:
                st.error('Invalid username or password.')
    with register_tab:
        with st.form('register_form', clear_on_submit=True):
            username = st.text_input('Username', key='register_username')
            display_name = st.text_input('Display Name')
            password = st.text_input('Password', type='password', key='register_password')
            password_confirm = st.text_input('Confirm Password', type='password')
            invitation_code = st.text_input('Invitation Code')
            register_clicked = st.form_submit_button('Register')
        if register_clicked:
            username = clean_text(username)
            display_name = clean_text(display_name)
            invitation_code = clean_text(invitation_code)
            if not username or not display_name or (not password) or (not invitation_code):
                st.error('Please complete all fields.')
            elif password != password_confirm:
                st.error('Passwords do not match.')
            else:
                success, message = register_user(username, display_name, password, invitation_code)
                if success:
                    st.success(message)
                else:
                    st.error(message)




# REVIEW_FIRST_REMOVE_LIGHTWEIGHT_MODE_V1
# THREE_ADDITIONAL_PRIZE_PAGES_V1
_MPX_PERIODS = ['Month', '3 months', '6 months', 'Annual (calendar year)']

_MPX_CONFIG = {'stallion': ('Stallion', 'Stallions', 'stallions', 'stallion_name', 'stallion_id'), 'breedingfarm': ('Breeding Farm', 'Breeding Farms', 'breeding_farms', 'breeding_farm_name', 'breeding_farm_id'), 'criteria': ('Checklist Criterion', 'Checklist Criteria', 'criteria', 'criteria_name', None)}

def _mpx_labels(rows):
    from collections import Counter
    cleaned = [(row['id'], str(row['name']).strip()) for row in rows if row['name'] is not None and str(row['name']).strip()]
    counts = Counter((name for _, name in cleaned))
    result, used = ({}, set())
    for key, name in cleaned:
        candidate = name if counts[name] == 1 else f'{name} [#{key}]'
        while candidate in used:
            candidate += f' [#{key}]'
        result[key] = candidate
        used.add(candidate)
    return result

def _mpx_fetch(owner_id, kind):
    _, _, table, column, field = _MPX_CONFIG[kind]
    conn = get_db_connection()
    try:
        refs = [dict(row) for row in conn.execute(f'SELECT id, "{column}" AS name FROM "{table}" WHERE owner_id = ? ORDER BY "{column}" COLLATE NOCASE, id', (owner_id,)).fetchall()]
        venues = [dict(row) for row in conn.execute('SELECT id, venue_name AS name FROM venues WHERE owner_id = ?', (owner_id,)).fetchall()]
        reference = f'"{field}"' if field else 'NULL'
        records = [dict(row) for row in conn.execute(f'SELECT id, date_of_race, prize, venue_id, checklist, {reference} AS reference_id FROM checklists WHERE owner_id = ?', (owner_id,)).fetchall()]
    finally:
        conn.close()
    return (_mpx_labels(refs), {row['id']: str(row['name']) for row in refs if row['name'] is not None}, _mpx_labels(venues), records)

def _mpx_checked(value):
    if isinstance(value, str):
        return value.strip().casefold() in {'1', 'true', 't', 'yes', 'y', 'on', 'checked'}
    return value is True or (not isinstance(value, bool) and isinstance(value, (int, float)) and (value == 1))

def _mpx_prepare(records, refs, raw_names, venues, chosen, first, end, kind):
    import json
    import math
    from collections import defaultdict
    selected = set(chosen)
    values = defaultdict(list)
    counts = defaultdict(int)
    stats = {'valid': 0, 'missing': 0, 'invalid': 0, 'invalid_dates': 0}
    criterion_ids = {raw_names[key]: key for key in selected} if kind == 'criteria' else {}
    for record in records:
        if kind == 'criteria':
            saved = record.get('checklist')
            if isinstance(saved, str):
                try:
                    saved = json.loads(saved)
                except (ValueError, TypeError):
                    saved = {}
            if not isinstance(saved, dict):
                saved = {}
            matched = [criterion_ids[name] for name, value in saved.items() if name in criterion_ids and _mpx_checked(value)]
        else:
            key = record.get('reference_id')
            matched = [key] if key in selected else []
        if not matched:
            continue
        racedate = parse_race_date(record.get('date_of_race'))
        if racedate is None:
            stats['invalid_dates'] += len(matched)
            continue
        if not first <= racedate < end:
            continue
        raw_prize = record.get('prize')
        if raw_prize is None or (isinstance(raw_prize, str) and (not raw_prize.strip())):
            stats['missing'] += len(matched)
            continue
        try:
            if isinstance(raw_prize, bool):
                raise ValueError('Boolean prize')
            prize = float(raw_prize)
            if not math.isfinite(prize) or prize < 0:
                raise ValueError('Invalid prize')
        except (TypeError, ValueError, OverflowError):
            stats['invalid'] += len(matched)
            continue
        venue = venues.get(record.get('venue_id'), '(No venue)')
        for key in matched:
            values[key, venue].append(prize)
            counts[key, venue] += 1
            stats['valid'] += 1
    amounts = {key: math.fsum(items) for key, items in values.items()}
    total_parts = defaultdict(list)
    for (key, _), amount in amounts.items():
        total_parts[key].append(amount)
    totals = {key: math.fsum(total_parts[key]) for key in chosen}
    grand_total = math.fsum(totals.values())
    if not math.isfinite(grand_total):
        raise ValueError('The recorded prize total exceeds the supported numeric range.')
    order = sorted(chosen, key=lambda key: (-totals[key], refs[key].casefold(), key))
    venue_order = sorted({venue for _, venue in amounts}, key=lambda value: (value.casefold(), value))
    stats.update(total=grand_total, venues=len(venue_order), entity_order=[refs[key] for key in order], venue_order=venue_order)
    label = _MPX_CONFIG[kind][0]
    total_column = 'Attributed Prize (JPY)' if kind == 'criteria' else 'Total Prize (JPY)'
    count_column = 'Criterion matches' if kind == 'criteria' else 'Valid-prize checklists'
    chart_rows = []
    table_rows = []
    for key in order:
        table_row = {label: refs[key], total_column: totals[key], count_column: sum((counts[key, venue] for venue in venue_order))}
        for venue in venue_order:
            amount = amounts.get((key, venue), 0.0)
            table_row[f'Venue: {venue}'] = amount
            if (key, venue) in amounts:
                chart_rows.append({'entity': refs[key], 'venue': venue, 'prize': amount, 'entity_total': totals[key], 'checklists': counts[key, venue]})
        table_rows.append(table_row)
    return (chart_rows, table_rows, stats)

def _mpx_page(kind):
    import calendar
    from datetime import datetime, timedelta
    from zoneinfo import ZoneInfo
    import pandas as pd
    owner_id = st.session_state.user_id
    label, plural, _, _, _ = _MPX_CONFIG[kind]
    prefix = f'mpx_{kind}_{owner_id}_'
    st.header(f'Prize a Month — {plural}')
    now = datetime.now(ZoneInfo('Asia/Tokyo'))
    first_col, second_col = st.columns(2)
    with first_col:
        year = int(st.number_input('Year', min_value=1980, max_value=2100, value=now.year, step=1, key=prefix + 'year'))
    with second_col:
        month = int(st.selectbox('Month', list(range(1, 13)), index=now.month - 1, format_func=lambda number: calendar.month_name[number], key=prefix + 'month'))
    period = st.radio('Data period', _MPX_PERIODS, horizontal=True, key=prefix + 'period')
    refs, raw_names, venues, records = _mpx_fetch(owner_id, kind)
    if not refs:
        st.info(f'No {plural.lower()} are registered for this account.')
        return
    options = sorted(refs, key=lambda key: (refs[key].casefold(), key))
    choices = st.multiselect(f'Compare {plural.lower()}', [None] + options, default=[None], format_func=lambda key: f'All {plural.lower()}' if key is None else refs[key], key=prefix + 'selection', help='All includes every registered item. Remove All to compare only individually selected items.')
    chosen = options if None in choices else choices
    if not chosen:
        st.info(f'Select at least one {label.lower()}.')
        return
    first, end = _mp_dates(year, month, period)
    try:
        chart_rows, table_rows, stats = _mpx_prepare(records, refs, raw_names, venues, chosen, first, end, kind)
    except (ValueError, OverflowError) as error:
        st.error(str(error))
        return
    chart = _mpx_criteria_chart if kind == 'criteria' else _mpx_chart
    chart(chart_rows, stats, label, kind, year, month, period=period)
    st.subheader('Venue breakdown')
    table = pd.DataFrame(table_rows)
    st.dataframe(table, hide_index=True, width='stretch', height=480)
    last = end - timedelta(days=1)
    st.download_button('Download comparison CSV', data=table.to_csv(index=False).encode('utf-8-sig'), file_name=f'prize_{kind}_{first.isoformat()}_to_{last.isoformat()}.csv', mime='text/csv', key=prefix + 'csv')

def _mpx_chart(chart_rows, stats, label, kind, year, month, *, period='Month'):
    import json
    from datetime import timedelta
    import streamlit.components.v1 as components
    first, end = _mp_dates(year, month, period)
    last = end - timedelta(days=1)
    entities = list(stats['entity_order'])
    if not entities:
        return
    payload = json.dumps({'rows': chart_rows, 'entities': entities, 'venues': list(stats['venue_order']), 'label': label, 'period': period, 'dates': f'{first.isoformat()} — {last.isoformat()}', 'total': stats['total'], 'valid': stats['valid'], 'missing': stats['missing'], 'invalid': stats['invalid'], 'invalid_dates': stats['invalid_dates']}, ensure_ascii=True, allow_nan=False)
    payload = payload.replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026')
    html = '<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width,initial-scale=1">\n<meta name="color-scheme" content="dark">\n<style>\n:root{\n  color-scheme:dark;\n  --bg:#0b1120;--panel:#111b2e;--raised:#17243b;\n  --line:#27354d;--fg:#edf3ff;--muted:#9aacc7;\n  --accent:#8ba9ff;\n}\n*{box-sizing:border-box}\n[hidden]{display:none!important}\nhtml,body{\n  margin:0;background:var(--bg);color:var(--fg);\n  font-family:Inter,ui-sans-serif,system-ui,-apple-system,\n    BlinkMacSystemFont,"Segoe UI",sans-serif;\n  -webkit-text-size-adjust:100%;\n  font-variant-numeric:tabular-nums;\n}\nbody{\n  padding:18px 18px 28px;\n  -webkit-overflow-scrolling:touch;\n}\n.header{\n  display:flex;justify-content:space-between;\n  gap:12px;align-items:flex-start;margin-bottom:18px;\n}\n.eyebrow{\n  font-size:10px;letter-spacing:.16em;\n  font-weight:700;color:var(--accent);margin-bottom:6px;\n}\n.title{\n  font-size:22px;font-weight:650;letter-spacing:-.025em;\n}\n.subtitle{\n  font-size:12px;color:var(--muted);\n  margin-top:7px;line-height:1.5;\n}\nbutton,select{\n  font:inherit;color:inherit;\n  border:1px solid var(--line);\n  background:var(--panel);border-radius:9px;\n  min-height:44px;padding:8px 12px;\n  touch-action:manipulation;font-size:14px;\n}\nselect{font-size:16px}\nbutton{cursor:pointer}\nbutton:disabled{opacity:.35;cursor:default}\nbutton:hover:not(:disabled){\n  border-color:#55729e;background:var(--raised);\n}\nbutton:focus-visible,select:focus-visible{\n  outline:2px solid #a6baff;outline-offset:3px;\n}\n.metrics{\n  display:grid;grid-template-columns:repeat(4,minmax(0,1fr));\n  gap:10px;margin-bottom:20px;\n}\n.metric{\n  text-align:left;min-height:95px;padding:15px;\n  background:linear-gradient(145deg,#14213a,#101a2d);\n  border-radius:13px;\n}\n.metric-label{\n  display:block;font-size:11px;font-weight:500;\n  color:var(--muted);margin-bottom:11px;\n}\n.metric-value{\n  display:block;font-size:clamp(17px,2.4vw,25px);\n  font-weight:650;letter-spacing:-.03em;\n  overflow-wrap:anywhere;\n}\n.metric:first-child{border-color:#3a547e}\n.metric:first-child .metric-value{color:#bbccff}\n.chart-panel{\n  border:1px solid var(--line);border-radius:14px;\n  padding:14px;background:var(--panel);\n}\n.chart-heading{\n  display:flex;justify-content:space-between;\n  align-items:center;gap:12px;\n}\n.section-title{font-size:14px;font-weight:650}\n.micro{\n  font-size:11px;line-height:1.5;color:var(--muted);\n}\n.quality{\n  font-size:11px;color:#b8c7e3;\n  background:transparent;border:none;\n  min-height:36px;padding:4px 6px;\n}\n#legend{\n  display:flex;flex-wrap:wrap;\n  gap:8px 14px;margin:14px 0 8px;\n}\n.legend-item{\n  display:inline-flex;align-items:center;gap:6px;\n  color:#bdcbe0;font-size:11px;overflow-wrap:anywhere;\n}\n.swatch{\n  display:inline-block;width:8px;height:8px;\n  border-radius:3px;flex-shrink:0;\n}\n.toolbar{\n  display:flex;flex-wrap:wrap;align-items:center;\n  justify-content:space-between;gap:10px;\n  margin:12px 0 6px;padding-top:12px;\n  border-top:1px solid var(--line);\n}\n.navigation{\n  display:flex;align-items:center;gap:8px;\n}\n.navigation button{min-width:44px;padding:8px}\n.size-label{\n  display:flex;gap:8px;align-items:center;\n  color:var(--muted);font-size:11px;\n}\n.size-label select{min-width:70px}\n.footer{\n  margin-top:12px;border-top:1px solid var(--line);\n  padding-top:12px;\n}\n#axis{display:block;width:100%;height:28px}\n.bar-row{\n  padding:9px 0 11px;border-top:1px solid #1c2a40;\n}\n.row-head{\n  display:flex;align-items:center;\n  justify-content:space-between;gap:10px;\n}\n.name{\n  flex:1;display:flex;gap:10px;align-items:center;\n  text-align:left;min-width:0;border:none;\n  background:transparent;padding:0;min-height:44px;\n}\n.name:hover:not(:disabled){\n  background:transparent;border-color:transparent;\n}\n.rank{\n  font-size:11px;width:23px;\n  color:#7087a9;flex-shrink:0;\n}\n.entity-name{\n  font-size:13px;font-weight:550;overflow-wrap:anywhere;\n}\n.row-total{\n  text-align:right;font-size:13px;font-weight:650;\n  max-width:45%;overflow-wrap:anywhere;\n}\n.bar{\n  display:block;width:100%;height:34px;touch-action:pan-y;\n}\n.segment{cursor:pointer}\n.segment:focus{\n  outline:none;stroke:#e9f1ff;stroke-width:2;\n}\n#tip{\n  position:absolute;z-index:30;width:390px;\n  max-width:calc(100% - 24px);max-height:65vh;\n  overflow:auto;-webkit-overflow-scrolling:touch;\n  background:#19263d;color:#edf3ff;\n  border:1px solid #48638b;border-radius:13px;\n  padding:15px;box-shadow:0 16px 50px #0009;\n  font-size:12px;line-height:1.6;overflow-wrap:anywhere;\n}\n#tip strong{\n  display:block;font-size:14px;margin:0 52px 4px 0;\n}\n.close{\n  float:right;min-height:36px;\n  padding:4px 8px;font-size:11px;\n}\n.tip-rule{\n  border-top:1px solid #344864;margin:10px 0;\n}\n.tip-line{\n  display:flex;justify-content:space-between;\n  gap:15px;margin:3px 0;\n}\n.tip-line span:first-child{color:#aabbd6}\n.tip-line span:last-child{\n  text-align:right;font-weight:600;\n}\n.breakdown{\n  width:100%;border-collapse:collapse;\n  margin-top:9px;font-size:11px;\n}\n.breakdown th{\n  text-align:left;color:#aabbd6;font-weight:500;\n  padding:6px 4px;border-bottom:1px solid #344864;\n}\n.breakdown td{\n  padding:6px 4px;border-bottom:1px solid #293b55;\n}\n.breakdown th:not(:first-child),\n.breakdown td:not(:first-child){text-align:right}\n.note{\n  color:#aabbd6;font-size:11px;margin-top:10px;\n}\n@media(max-width:650px){\n  body{padding:12px}\n  .metrics{\n    grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;\n  }\n  .metric{min-height:85px;padding:12px}\n  .title{font-size:19px}\n  .chart-panel{padding:10px}\n  .metric-value{font-size:21px}\n  .header{margin-bottom:14px}\n}\n@media(prefers-reduced-motion:reduce){\n  *{scroll-behavior:auto!important}\n}\n</style>\n</head>\n<body>\n<header class="header">\n  <div>\n    <div class="eyebrow">PRIZE ANALYTICS</div>\n    <div id="title" class="title"></div>\n    <div id="subtitle" class="subtitle"></div>\n  </div>\n  <button\n    id="about"\n    type="button"\n    aria-label="About these totals">\n    About totals\n  </button>\n</header>\n\n<div class="metrics">\n  <button type="button" class="metric" id="kpiTotal">\n    <span class="metric-label">Recorded prize</span>\n    <span class="metric-value" id="total"></span>\n  </button>\n  <button type="button" class="metric" id="kpiRecords">\n    <span class="metric-label">Valid-prize checklists</span>\n    <span class="metric-value" id="records"></span>\n  </button>\n  <button type="button" class="metric" id="kpiNames">\n    <span class="metric-label" id="namesLabel"></span>\n    <span class="metric-value" id="names"></span>\n  </button>\n  <button type="button" class="metric" id="kpiVenues">\n    <span class="metric-label">Venues</span>\n    <span class="metric-value" id="venues"></span>\n  </button>\n</div>\n\n<section class="chart-panel">\n  <div class="chart-heading">\n    <div>\n      <div class="section-title">Prize by venue</div>\n      <div class="micro">\n        Ranked by total prize. Tap a segment for details;\n        tap a name for every venue.\n      </div>\n    </div>\n    <button\n      id="quality"\n      class="quality"\n      type="button">\n    </button>\n  </div>\n\n  <div id="legend"></div>\n\n  <div class="toolbar">\n    <div class="navigation">\n      <button\n        id="previous"\n        type="button"\n        aria-label="Previous chart view">\n        Previous\n      </button>\n      <span id="page" class="micro"></span>\n      <button\n        id="next"\n        type="button"\n        aria-label="Next chart view">\n        Next\n      </button>\n    </div>\n    <label class="size-label" for="pageSize">\n      Bars per view\n      <select id="pageSize">\n        <option>8</option>\n        <option>12</option>\n        <option>20</option>\n        <option selected>50</option>\n        <option>100</option>\n      </select>\n    </label>\n  </div>\n\n  <svg id="axis" aria-label="Recorded prize scale"></svg>\n  <div id="rows"></div>\n\n  <div class="toolbar footer">\n    <span id="range" class="micro"></span>\n    <div class="navigation">\n      <button id="previousBottom" type="button">Previous</button>\n      <button id="nextBottom" type="button">Next</button>\n    </div>\n  </div>\n</section>\n\n<div\n  id="tip"\n  role="dialog"\n  aria-label="Prize details"\n  hidden>\n</div>\n\n<script>\n"use strict";\n\nconst data=__MPD_DATA__;\nconst byId=id=>document.getElementById(id);\nconst ns="http://www.w3.org/2000/svg";\nconst tip=byId("tip");\n\nconst colors=[\n  "#88a8ff","#55d4c4","#f0bb72","#bd9bff","#f08fa8",\n  "#70bbeb","#b6d87c","#de9be2","#ed9c72","#a1b8d4",\n  "#6798e8","#39b4a6","#d5a35d","#9874dd","#ce718d",\n  "#5499c5","#92b15e","#bb79bd","#c97e53","#7b95b5"\n];\n\nconst color=index=>index<colors.length\n  ?colors[index]\n  :"hsl("+((index*137.508)%360)+",65%,65%)";\n\nconst number=value=>new Intl.NumberFormat(\n  undefined,\n  {maximumFractionDigits:20}\n).format(value);\n\nconst money=value=>"JPY "+number(value);\nconst percent=value=>(value*100).toFixed(1)+"%";\n\nconst matrix=new Map();\nconst totals=new Map();\n\ndata.entities.forEach(name=>{\n  matrix.set(name,new Map());\n  totals.set(name,0);\n});\n\ndata.rows.forEach(row=>{\n  if(matrix.has(row.entity)){\n    matrix.get(row.entity).set(row.venue,row);\n    totals.set(row.entity,row.entity_total);\n  }\n});\n\nconst maximum=Math.max(\n  1,\n  data.entities.reduce(\n    (current,name)=>Math.max(\n      current,\n      totals.get(name)||0\n    ),\n    0\n  )\n);\n\nlet page=0;\nlet pageSize=50;\nlet entries=new Map();\nlet active=null;\nlet pinned=false;\nlet hideTimer=null;\n\nbyId("title").textContent=\n  data.label+" prize comparison";\n\nbyId("subtitle").textContent=\n  data.period+"  /  "+data.dates;\n\nbyId("total").textContent=money(data.total);\nbyId("records").textContent=number(data.valid);\n\nbyId("namesLabel").textContent=\n  "Selected "+\n  (\n    data.label==="Horse Owner"\n      ?"horse owners"\n      :data.label.toLowerCase()+"s"\n  );\n\nbyId("names").textContent=\n  number(data.entities.length);\n\nbyId("venues").textContent=\n  number(data.venues.length);\n\nconst excluded=\n  data.missing+data.invalid+data.invalid_dates;\n\nbyId("quality").textContent=excluded\n  ?number(excluded)+" excluded records"\n  :"Recorded data";\n\ndata.venues.forEach((name,index)=>{\n  const item=document.createElement("span");\n  const swatch=document.createElement("span");\n  const label=document.createElement("span");\n\n  item.className="legend-item";\n  swatch.className="swatch";\n  swatch.style.background=color(index);\n  label.textContent=name;\n\n  item.append(swatch,label);\n  byId("legend").appendChild(item);\n});\n\nfunction text(parent,tag,value,className){\n  const item=document.createElement(tag);\n  item.textContent=value;\n\n  if(className){\n    item.className=className;\n  }\n\n  parent.appendChild(item);\n  return item;\n}\n\nfunction line(key,value){\n  const row=document.createElement("div");\n  row.className="tip-line";\n\n  text(row,"span",key);\n  text(row,"span",value);\n  tip.appendChild(row);\n}\n\nfunction rule(){\n  const item=document.createElement("div");\n  item.className="tip-rule";\n  tip.appendChild(item);\n}\n\nfunction resetTip(){\n  tip.replaceChildren();\n\n  const close=text(\n    tip,\n    "button",\n    "Close",\n    "close"\n  );\n\n  close.type="button";\n  close.addEventListener("click",hide);\n}\n\nfunction highlight(){\n  entries.forEach((entry,entityIndex)=>{\n    entry.segments.forEach((rect,venueIndex)=>{\n      rect.setAttribute(\n        "stroke",\n        active&&\n        active.type==="bar"&&\n        active.ei===entityIndex&&\n        active.vi===venueIndex\n          ?"#edf3ff"\n          :"none"\n      );\n    });\n  });\n}\n\nfunction hide(){\n  clearTimeout(hideTimer);\n  tip.hidden=true;\n  active=null;\n  pinned=false;\n  document.body.style.paddingBottom="28px";\n  highlight();\n}\n\nfunction anchor(){\n  if(!active){\n    return null;\n  }\n\n  if(active.type==="bar"){\n    return (\n      entries.get(active.ei)||{}\n    ).svg;\n  }\n\n  return byId(active.id);\n}\n\nfunction place(scroll){\n  const item=anchor();\n\n  if(!item){\n    return;\n  }\n\n  tip.hidden=false;\n\n  const box=item.getBoundingClientRect();\n  const width=tip.offsetWidth;\n\n  tip.style.left=Math.max(\n    12,\n    Math.min(\n      box.left+window.scrollX,\n      window.innerWidth-width-12\n    )\n  )+"px";\n\n  // Bar details stay below the selected bar.\n  tip.style.top=(\n    box.bottom+window.scrollY+8\n  )+"px";\n\n  document.body.style.paddingBottom=(\n    tip.offsetHeight+30\n  )+"px";\n\n  if(scroll){\n    const rect=tip.getBoundingClientRect();\n\n    if(\n      rect.bottom>window.innerHeight||\n      rect.top<0\n    ){\n      tip.scrollIntoView({\n        block:"nearest",\n        behavior:window.matchMedia(\n          "(prefers-reduced-motion: reduce)"\n        ).matches\n          ?"auto"\n          :"smooth"\n      });\n    }\n  }\n}\n\nfunction about(id,pin){\n  clearTimeout(hideTimer);\n  active={type:"about",id:id};\n  pinned=pin;\n\n  resetTip();\n\n  text(\n    tip,\n    "strong",\n    "About the recorded totals"\n  );\n\n  text(tip,"div",data.dates,"micro");\n  rule();\n\n  line("Recorded prize",money(data.total));\n  line("Valid-prize checklists",number(data.valid));\n  line("Missing prize",number(data.missing));\n  line("Invalid prize",number(data.invalid));\n  line("Invalid race date",number(data.invalid_dates));\n\n  text(\n    tip,\n    "div",\n    "Groups saved race prizes by the checklist stallion or breeding farm. These are horse race prizes, not fees or payments to a stallion or breeding farm. Invalid-date records cannot be assigned to a period. Uses your saved checklist prizes and race dates, "+\n    "across all finishing places. Review filters do not apply. "+\n    "Zero prizes are valid; missing, negative and non-finite "+\n    "prizes are excluded. These totals are not calculated "+\n    "jockey fees, trainer fees or ownership payout shares. "+\n    "Missing reference names are not selectable. "+\n    "A calendar-year period includes January–December; "+\n    "rolling periods end in the selected month.",\n    "note"\n  );\n\n  highlight();\n  place(pin);\n}\n\nfunction barDetails(entityIndex,venueIndex,pin){\n  clearTimeout(hideTimer);\n\n  const entry=entries.get(entityIndex);\n\n  if(!entry){\n    return;\n  }\n\n  const name=data.entities[entityIndex];\n  const total=totals.get(name)||0;\n\n  const row=venueIndex===null\n    ?null\n    :matrix.get(name).get(data.venues[venueIndex]);\n\n  active={\n    type:"bar",\n    ei:entityIndex,\n    vi:venueIndex\n  };\n\n  pinned=pin;\n  resetTip();\n\n  text(tip,"strong",name);\n  text(tip,"div",data.dates,"micro");\n  rule();\n\n  if(venueIndex!==null){\n    line("Venue",data.venues[venueIndex]);\n    line("Venue prize",money(row?row.prize:0));\n\n    line(\n      "Share of participant total",\n      percent(\n        total>0\n          ?(row?row.prize:0)/total\n          :0\n      )\n    );\n\n    line(\n      "Valid-prize checklists",\n      number(row?row.checklists:0)\n    );\n\n    rule();\n  }\n\n  line("Participant total",money(total));\n\n  line(\n    "Share of comparison total",\n    percent(\n      data.total>0\n        ?total/data.total\n        :0\n    )\n  );\n\n  if(venueIndex===null){\n    line(\n      "Valid-prize checklists",\n      number(\n        Array.from(\n          matrix.get(name).values()\n        ).reduce(\n          (sum,item)=>sum+item.checklists,\n          0\n        )\n      )\n    );\n\n    if(data.venues.length){\n      const table=document.createElement("table");\n      table.className="breakdown";\n\n      const head=document.createElement("tr");\n\n      ["Venue","Prize (JPY)","Records"].forEach(value=>{\n        text(head,"th",value);\n      });\n\n      table.appendChild(head);\n\n      data.venues.forEach(venue=>{\n        const record=matrix.get(name).get(venue);\n        const tableRow=document.createElement("tr");\n\n        text(tableRow,"td",venue);\n\n        text(\n          tableRow,\n          "td",\n          number(record?record.prize:0)\n        );\n\n        text(\n          tableRow,\n          "td",\n          number(record?record.checklists:0)\n        );\n\n        table.appendChild(tableRow);\n      });\n\n      tip.appendChild(table);\n\n    }else{\n      text(\n        tip,\n        "div",\n        "No valid prize values were recorded for this selection.",\n        "note"\n      );\n    }\n  }\n\n  highlight();\n  place(pin);\n}\n\nfunction laterHide(){\n  if(!pinned){\n    clearTimeout(hideTimer);\n    hideTimer=setTimeout(hide,180);\n  }\n}\n\nfunction svgElement(svg,tag,attributes,value){\n  const node=document.createElementNS(ns,tag);\n\n  Object.entries(attributes).forEach(([key,item])=>{\n    node.setAttribute(key,String(item));\n  });\n\n  if(value!==undefined){\n    node.textContent=value;\n  }\n\n  svg.appendChild(node);\n  return node;\n}\n\nfunction bindSegment(node,entityIndex,venueIndex){\n  node.setAttribute("tabindex","0");\n  node.setAttribute("role","button");\n  node.classList.add("segment");\n\n  node.setAttribute(\n    "aria-label",\n    data.entities[entityIndex]+", "+\n    (\n      venueIndex===null\n        ?"all venues"\n        :data.venues[venueIndex]\n    )+", show prize details"\n  );\n\n  node.addEventListener("click",()=>{\n    barDetails(entityIndex,venueIndex,true);\n  });\n\n  node.addEventListener("keydown",event=>{\n    if(\n      event.key==="Enter"||\n      event.key===" "\n    ){\n      event.preventDefault();\n      barDetails(entityIndex,venueIndex,true);\n    }\n  });\n\n  node.addEventListener("pointerenter",event=>{\n    if(\n      event.pointerType==="mouse"&&\n      !pinned\n    ){\n      barDetails(entityIndex,venueIndex,false);\n    }\n  });\n\n  node.addEventListener("pointerleave",laterHide);\n\n  node.addEventListener("focus",()=>{\n    if(!pinned){\n      barDetails(entityIndex,venueIndex,false);\n    }\n  });\n\n  node.addEventListener("blur",laterHide);\n}\n\nfunction paint(){\n  const axis=byId("axis");\n  const width=Math.max(\n    240,\n    axis.clientWidth||700\n  );\n\n  axis.replaceChildren();\n  axis.setAttribute(\n    "viewBox",\n    "0 0 "+width+" 28"\n  );\n\n  [0,maximum/2,maximum].forEach((value,index)=>{\n    svgElement(\n      axis,\n      "text",\n      {\n        x:(value/maximum)*width,\n        y:19,\n        fill:"#8398b8",\n        "font-size":10,\n        "text-anchor":index===0\n          ?"start"\n          :index===2\n            ?"end"\n            :"middle"\n      },\n      new Intl.NumberFormat(\n        undefined,\n        {\n          notation:"compact",\n          maximumFractionDigits:1\n        }\n      ).format(value)\n    );\n  });\n\n  entries.forEach((entry,entityIndex)=>{\n    entry.svg.replaceChildren();\n    entry.segments=new Map();\n\n    const width=Math.max(\n      240,\n      entry.svg.clientWidth||700\n    );\n\n    entry.svg.setAttribute(\n      "viewBox",\n      "0 0 "+width+" 34"\n    );\n\n    const hit=svgElement(\n      entry.svg,\n      "rect",\n      {\n        x:0,\n        y:0,\n        width:width,\n        height:34,\n        rx:5,\n        fill:"#0c1526"\n      }\n    );\n\n    bindSegment(\n      hit,\n      entityIndex,\n      null\n    );\n\n    let offset=0;\n    const name=data.entities[entityIndex];\n\n    data.venues.forEach((venue,venueIndex)=>{\n      const row=matrix.get(name).get(venue);\n      const value=row?row.prize:0;\n\n      if(value>0){\n        const rect=svgElement(\n          entry.svg,\n          "rect",\n          {\n            x:(offset/maximum)*width,\n            y:3,\n            width:(value/maximum)*width,\n            height:28,\n            fill:color(venueIndex),\n            stroke:"none",\n            "stroke-width":2\n          }\n        );\n\n        entry.segments.set(\n          venueIndex,\n          rect\n        );\n\n        bindSegment(\n          rect,\n          entityIndex,\n          venueIndex\n        );\n      }\n\n      offset+=value;\n    });\n  });\n\n  highlight();\n\n  if(active&&!tip.hidden){\n    place(false);\n  }\n}\n\nfunction render(){\n  byId("rows").replaceChildren();\n  entries=new Map();\n\n  const start=page*pageSize;\n\n  const end=Math.min(\n    data.entities.length,\n    start+pageSize\n  );\n\n  for(\n    let entityIndex=start;\n    entityIndex<end;\n    entityIndex++\n  ){\n    const row=document.createElement("section");\n    const head=document.createElement("div");\n    const name=document.createElement("button");\n    const total=document.createElement("span");\n    const svg=document.createElementNS(ns,"svg");\n\n    row.className="bar-row";\n    head.className="row-head";\n\n    name.type="button";\n    name.className="name";\n\n    text(\n      name,\n      "span",\n      String(entityIndex+1).padStart(2,"0"),\n      "rank"\n    );\n\n    text(\n      name,\n      "span",\n      data.entities[entityIndex],\n      "entity-name"\n    );\n\n    name.addEventListener("click",()=>{\n      barDetails(entityIndex,null,true);\n    });\n\n    total.className="row-total";\n    total.textContent=money(\n      totals.get(data.entities[entityIndex])||0\n    );\n\n    head.append(name,total);\n\n    svg.classList.add("bar");\n    svg.setAttribute("role","group");\n\n    svg.setAttribute(\n      "aria-label",\n      data.entities[entityIndex]+" prize by venue"\n    );\n\n    row.append(head,svg);\n    byId("rows").appendChild(row);\n\n    entries.set(\n      entityIndex,\n      {\n        svg:svg,\n        segments:new Map()\n      }\n    );\n  }\n\n  const pages=Math.max(\n    1,\n    Math.ceil(data.entities.length/pageSize)\n  );\n\n  byId("page").textContent=\n    (page+1)+" / "+pages;\n\n  byId("range").textContent=\n    "Showing "+(start+1)+"–"+end+\n    " of "+data.entities.length+\n    "  ·  Same prize scale across views";\n\n  ["previous","previousBottom"].forEach(id=>{\n    byId(id).disabled=page===0;\n  });\n\n  ["next","nextBottom"].forEach(id=>{\n    byId(id).disabled=page>=pages-1;\n  });\n\n  paint();\n}\n\nfunction move(amount){\n  hide();\n\n  page=Math.max(\n    0,\n    Math.min(\n      Math.ceil(data.entities.length/pageSize)-1,\n      page+amount\n    )\n  );\n\n  render();\n  window.scrollTo({top:0});\n}\n\n["previous","previousBottom"].forEach(id=>{\n  byId(id).addEventListener("click",()=>{\n    move(-1);\n  });\n});\n\n["next","nextBottom"].forEach(id=>{\n  byId(id).addEventListener("click",()=>{\n    move(1);\n  });\n});\n\nbyId("pageSize").addEventListener("change",event=>{\n  hide();\n  pageSize=Number(event.target.value);\n  page=0;\n  render();\n});\n\n[\n  "about",\n  "quality",\n  "kpiTotal",\n  "kpiRecords",\n  "kpiNames",\n  "kpiVenues"\n].forEach(id=>{\n  const item=byId(id);\n\n  item.addEventListener("click",()=>{\n    about(id,true);\n  });\n\n  item.addEventListener("pointerenter",event=>{\n    if(\n      event.pointerType==="mouse"&&\n      !pinned\n    ){\n      about(id,false);\n    }\n  });\n\n  item.addEventListener(\n    "pointerleave",\n    laterHide\n  );\n});\n\ntip.addEventListener("pointerenter",()=>{\n  clearTimeout(hideTimer);\n});\n\ntip.addEventListener(\n  "pointerleave",\n  laterHide\n);\n\ndocument.addEventListener("pointerdown",event=>{\n  if(\n    !tip.hidden&&\n    !tip.contains(event.target)&&\n    !event.target.closest(\n      ".bar-row,.metric,#about,#quality"\n    )\n  ){\n    hide();\n  }\n});\n\ndocument.addEventListener("keydown",event=>{\n  if(event.key==="Escape"){\n    hide();\n  }\n});\n\nlet resizeTimer;\n\nwindow.addEventListener("resize",()=>{\n  clearTimeout(resizeTimer);\n  resizeTimer=setTimeout(paint,100);\n});\n\nrender();\n</script>\n</body>\n</html>'
    components.html(html.replace('__MPD_DATA__', payload, 1), height=880, scrolling=True)

def _mpx_criteria_chart(chart_rows, stats, label, kind, year, month, *, period='Month'):
    import json
    from datetime import timedelta
    import streamlit.components.v1 as components
    first, end = _mp_dates(year, month, period)
    last = end - timedelta(days=1)
    entities = list(stats['entity_order'])
    if not entities:
        return
    payload = json.dumps({'rows': chart_rows, 'entities': entities, 'venues': list(stats['venue_order']), 'label': label, 'period': period, 'dates': f'{first.isoformat()} — {last.isoformat()}', 'total': stats['total'], 'valid': stats['valid'], 'missing': stats['missing'], 'invalid': stats['invalid'], 'invalid_dates': stats['invalid_dates']}, ensure_ascii=True, allow_nan=False)
    payload = payload.replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026')
    html = '<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width,initial-scale=1">\n<meta name="color-scheme" content="dark">\n<style>\n:root{\n  color-scheme:dark;\n  --bg:#0b1120;--panel:#111b2e;--raised:#17243b;\n  --line:#27354d;--fg:#edf3ff;--muted:#9aacc7;\n  --accent:#8ba9ff;\n}\n*{box-sizing:border-box}\n[hidden]{display:none!important}\nhtml,body{\n  margin:0;background:var(--bg);color:var(--fg);\n  font-family:Inter,ui-sans-serif,system-ui,-apple-system,\n    BlinkMacSystemFont,"Segoe UI",sans-serif;\n  -webkit-text-size-adjust:100%;\n  font-variant-numeric:tabular-nums;\n}\nbody{\n  padding:18px 18px 28px;\n  -webkit-overflow-scrolling:touch;\n}\n.header{\n  display:flex;justify-content:space-between;\n  gap:12px;align-items:flex-start;margin-bottom:18px;\n}\n.eyebrow{\n  font-size:10px;letter-spacing:.16em;\n  font-weight:700;color:var(--accent);margin-bottom:6px;\n}\n.title{\n  font-size:22px;font-weight:650;letter-spacing:-.025em;\n}\n.subtitle{\n  font-size:12px;color:var(--muted);\n  margin-top:7px;line-height:1.5;\n}\nbutton,select{\n  font:inherit;color:inherit;\n  border:1px solid var(--line);\n  background:var(--panel);border-radius:9px;\n  min-height:44px;padding:8px 12px;\n  touch-action:manipulation;font-size:14px;\n}\nselect{font-size:16px}\nbutton{cursor:pointer}\nbutton:disabled{opacity:.35;cursor:default}\nbutton:hover:not(:disabled){\n  border-color:#55729e;background:var(--raised);\n}\nbutton:focus-visible,select:focus-visible{\n  outline:2px solid #a6baff;outline-offset:3px;\n}\n.metrics{\n  display:grid;grid-template-columns:repeat(4,minmax(0,1fr));\n  gap:10px;margin-bottom:20px;\n}\n.metric{\n  text-align:left;min-height:95px;padding:15px;\n  background:linear-gradient(145deg,#14213a,#101a2d);\n  border-radius:13px;\n}\n.metric-label{\n  display:block;font-size:11px;font-weight:500;\n  color:var(--muted);margin-bottom:11px;\n}\n.metric-value{\n  display:block;font-size:clamp(17px,2.4vw,25px);\n  font-weight:650;letter-spacing:-.03em;\n  overflow-wrap:anywhere;\n}\n.metric:first-child{border-color:#3a547e}\n.metric:first-child .metric-value{color:#bbccff}\n.chart-panel{\n  border:1px solid var(--line);border-radius:14px;\n  padding:14px;background:var(--panel);\n}\n.chart-heading{\n  display:flex;justify-content:space-between;\n  align-items:center;gap:12px;\n}\n.section-title{font-size:14px;font-weight:650}\n.micro{\n  font-size:11px;line-height:1.5;color:var(--muted);\n}\n.quality{\n  font-size:11px;color:#b8c7e3;\n  background:transparent;border:none;\n  min-height:36px;padding:4px 6px;\n}\n#legend{\n  display:flex;flex-wrap:wrap;\n  gap:8px 14px;margin:14px 0 8px;\n}\n.legend-item{\n  display:inline-flex;align-items:center;gap:6px;\n  color:#bdcbe0;font-size:11px;overflow-wrap:anywhere;\n}\n.swatch{\n  display:inline-block;width:8px;height:8px;\n  border-radius:3px;flex-shrink:0;\n}\n.toolbar{\n  display:flex;flex-wrap:wrap;align-items:center;\n  justify-content:space-between;gap:10px;\n  margin:12px 0 6px;padding-top:12px;\n  border-top:1px solid var(--line);\n}\n.navigation{\n  display:flex;align-items:center;gap:8px;\n}\n.navigation button{min-width:44px;padding:8px}\n.size-label{\n  display:flex;gap:8px;align-items:center;\n  color:var(--muted);font-size:11px;\n}\n.size-label select{min-width:70px}\n.footer{\n  margin-top:12px;border-top:1px solid var(--line);\n  padding-top:12px;\n}\n#axis{display:block;width:100%;height:28px}\n.bar-row{\n  padding:9px 0 11px;border-top:1px solid #1c2a40;\n}\n.row-head{\n  display:flex;align-items:center;\n  justify-content:space-between;gap:10px;\n}\n.name{\n  flex:1;display:flex;gap:10px;align-items:center;\n  text-align:left;min-width:0;border:none;\n  background:transparent;padding:0;min-height:44px;\n}\n.name:hover:not(:disabled){\n  background:transparent;border-color:transparent;\n}\n.rank{\n  font-size:11px;width:23px;\n  color:#7087a9;flex-shrink:0;\n}\n.entity-name{\n  font-size:13px;font-weight:550;overflow-wrap:anywhere;\n}\n.row-total{\n  text-align:right;font-size:13px;font-weight:650;\n  max-width:45%;overflow-wrap:anywhere;\n}\n.bar{\n  display:block;width:100%;height:34px;touch-action:pan-y;\n}\n.segment{cursor:pointer}\n.segment:focus{\n  outline:none;stroke:#e9f1ff;stroke-width:2;\n}\n#tip{\n  position:absolute;z-index:30;width:390px;\n  max-width:calc(100% - 24px);max-height:65vh;\n  overflow:auto;-webkit-overflow-scrolling:touch;\n  background:#19263d;color:#edf3ff;\n  border:1px solid #48638b;border-radius:13px;\n  padding:15px;box-shadow:0 16px 50px #0009;\n  font-size:12px;line-height:1.6;overflow-wrap:anywhere;\n}\n#tip strong{\n  display:block;font-size:14px;margin:0 52px 4px 0;\n}\n.close{\n  float:right;min-height:36px;\n  padding:4px 8px;font-size:11px;\n}\n.tip-rule{\n  border-top:1px solid #344864;margin:10px 0;\n}\n.tip-line{\n  display:flex;justify-content:space-between;\n  gap:15px;margin:3px 0;\n}\n.tip-line span:first-child{color:#aabbd6}\n.tip-line span:last-child{\n  text-align:right;font-weight:600;\n}\n.breakdown{\n  width:100%;border-collapse:collapse;\n  margin-top:9px;font-size:11px;\n}\n.breakdown th{\n  text-align:left;color:#aabbd6;font-weight:500;\n  padding:6px 4px;border-bottom:1px solid #344864;\n}\n.breakdown td{\n  padding:6px 4px;border-bottom:1px solid #293b55;\n}\n.breakdown th:not(:first-child),\n.breakdown td:not(:first-child){text-align:right}\n.note{\n  color:#aabbd6;font-size:11px;margin-top:10px;\n}\n@media(max-width:650px){\n  body{padding:12px}\n  .metrics{\n    grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;\n  }\n  .metric{min-height:85px;padding:12px}\n  .title{font-size:19px}\n  .chart-panel{padding:10px}\n  .metric-value{font-size:21px}\n  .header{margin-bottom:14px}\n}\n@media(prefers-reduced-motion:reduce){\n  *{scroll-behavior:auto!important}\n}\n</style>\n</head>\n<body>\n<header class="header">\n  <div>\n    <div class="eyebrow">PRIZE ANALYTICS</div>\n    <div id="title" class="title"></div>\n    <div id="subtitle" class="subtitle"></div>\n  </div>\n  <button\n    id="about"\n    type="button"\n    aria-label="About these totals">\n    About totals\n  </button>\n</header>\n\n<div class="metrics">\n  <button type="button" class="metric" id="kpiTotal">\n    <span class="metric-label">Attributed prize</span>\n    <span class="metric-value" id="total"></span>\n  </button>\n  <button type="button" class="metric" id="kpiRecords">\n    <span class="metric-label">Criterion matches</span>\n    <span class="metric-value" id="records"></span>\n  </button>\n  <button type="button" class="metric" id="kpiNames">\n    <span class="metric-label" id="namesLabel"></span>\n    <span class="metric-value" id="names"></span>\n  </button>\n  <button type="button" class="metric" id="kpiVenues">\n    <span class="metric-label">Venues</span>\n    <span class="metric-value" id="venues"></span>\n  </button>\n</div>\n\n<section class="chart-panel">\n  <div class="chart-heading">\n    <div>\n      <div class="section-title">Prize by venue</div>\n      <div class="micro">\n        Ranked by total prize. Tap a segment for details;\n        tap a name for every venue.\n      </div>\n    </div>\n    <button\n      id="quality"\n      class="quality"\n      type="button">\n    </button>\n  </div>\n\n  <div id="legend"></div>\n\n  <div class="toolbar">\n    <div class="navigation">\n      <button\n        id="previous"\n        type="button"\n        aria-label="Previous chart view">\n        Previous\n      </button>\n      <span id="page" class="micro"></span>\n      <button\n        id="next"\n        type="button"\n        aria-label="Next chart view">\n        Next\n      </button>\n    </div>\n    <label class="size-label" for="pageSize">\n      Bars per view\n      <select id="pageSize">\n        <option>8</option>\n        <option>12</option>\n        <option>20</option>\n        <option selected>50</option>\n        <option>100</option>\n      </select>\n    </label>\n  </div>\n\n  <svg id="axis" aria-label="Attributed prize scale"></svg>\n  <div id="rows"></div>\n\n  <div class="toolbar footer">\n    <span id="range" class="micro"></span>\n    <div class="navigation">\n      <button id="previousBottom" type="button">Previous</button>\n      <button id="nextBottom" type="button">Next</button>\n    </div>\n  </div>\n</section>\n\n<div\n  id="tip"\n  role="dialog"\n  aria-label="Prize details"\n  hidden>\n</div>\n\n<script>\n"use strict";\n\nconst data=__MPD_DATA__;\nconst byId=id=>document.getElementById(id);\nconst ns="http://www.w3.org/2000/svg";\nconst tip=byId("tip");\n\nconst colors=[\n  "#88a8ff","#55d4c4","#f0bb72","#bd9bff","#f08fa8",\n  "#70bbeb","#b6d87c","#de9be2","#ed9c72","#a1b8d4",\n  "#6798e8","#39b4a6","#d5a35d","#9874dd","#ce718d",\n  "#5499c5","#92b15e","#bb79bd","#c97e53","#7b95b5"\n];\n\nconst color=index=>index<colors.length\n  ?colors[index]\n  :"hsl("+((index*137.508)%360)+",65%,65%)";\n\nconst number=value=>new Intl.NumberFormat(\n  undefined,\n  {maximumFractionDigits:20}\n).format(value);\n\nconst money=value=>"JPY "+number(value);\nconst percent=value=>(value*100).toFixed(1)+"%";\n\nconst matrix=new Map();\nconst totals=new Map();\n\ndata.entities.forEach(name=>{\n  matrix.set(name,new Map());\n  totals.set(name,0);\n});\n\ndata.rows.forEach(row=>{\n  if(matrix.has(row.entity)){\n    matrix.get(row.entity).set(row.venue,row);\n    totals.set(row.entity,row.entity_total);\n  }\n});\n\nconst maximum=Math.max(\n  1,\n  data.entities.reduce(\n    (current,name)=>Math.max(\n      current,\n      totals.get(name)||0\n    ),\n    0\n  )\n);\n\nlet page=0;\nlet pageSize=50;\nlet entries=new Map();\nlet active=null;\nlet pinned=false;\nlet hideTimer=null;\n\nbyId("title").textContent=\n  data.label+" prize comparison";\n\nbyId("subtitle").textContent=\n  data.period+"  /  "+data.dates;\n\nbyId("total").textContent=money(data.total);\nbyId("records").textContent=number(data.valid);\n\nbyId("namesLabel").textContent=\n  "Selected "+\n  (\n    data.label==="Horse Owner"\n      ?"horse owners"\n      :"checklist criteria"\n  );\n\nbyId("names").textContent=\n  number(data.entities.length);\n\nbyId("venues").textContent=\n  number(data.venues.length);\n\nconst excluded=\n  data.missing+data.invalid+data.invalid_dates;\n\nbyId("quality").textContent=excluded\n  ?number(excluded)+" excluded criterion matches"\n  :"Criterion attribution";\n\ndata.venues.forEach((name,index)=>{\n  const item=document.createElement("span");\n  const swatch=document.createElement("span");\n  const label=document.createElement("span");\n\n  item.className="legend-item";\n  swatch.className="swatch";\n  swatch.style.background=color(index);\n  label.textContent=name;\n\n  item.append(swatch,label);\n  byId("legend").appendChild(item);\n});\n\nfunction text(parent,tag,value,className){\n  const item=document.createElement(tag);\n  item.textContent=value;\n\n  if(className){\n    item.className=className;\n  }\n\n  parent.appendChild(item);\n  return item;\n}\n\nfunction line(key,value){\n  const row=document.createElement("div");\n  row.className="tip-line";\n\n  text(row,"span",key);\n  text(row,"span",value);\n  tip.appendChild(row);\n}\n\nfunction rule(){\n  const item=document.createElement("div");\n  item.className="tip-rule";\n  tip.appendChild(item);\n}\n\nfunction resetTip(){\n  tip.replaceChildren();\n\n  const close=text(\n    tip,\n    "button",\n    "Close",\n    "close"\n  );\n\n  close.type="button";\n  close.addEventListener("click",hide);\n}\n\nfunction highlight(){\n  entries.forEach((entry,entityIndex)=>{\n    entry.segments.forEach((rect,venueIndex)=>{\n      rect.setAttribute(\n        "stroke",\n        active&&\n        active.type==="bar"&&\n        active.ei===entityIndex&&\n        active.vi===venueIndex\n          ?"#edf3ff"\n          :"none"\n      );\n    });\n  });\n}\n\nfunction hide(){\n  clearTimeout(hideTimer);\n  tip.hidden=true;\n  active=null;\n  pinned=false;\n  document.body.style.paddingBottom="28px";\n  highlight();\n}\n\nfunction anchor(){\n  if(!active){\n    return null;\n  }\n\n  if(active.type==="bar"){\n    return (\n      entries.get(active.ei)||{}\n    ).svg;\n  }\n\n  return byId(active.id);\n}\n\nfunction place(scroll){\n  const item=anchor();\n\n  if(!item){\n    return;\n  }\n\n  tip.hidden=false;\n\n  const box=item.getBoundingClientRect();\n  const width=tip.offsetWidth;\n\n  tip.style.left=Math.max(\n    12,\n    Math.min(\n      box.left+window.scrollX,\n      window.innerWidth-width-12\n    )\n  )+"px";\n\n  // Bar details stay below the selected bar.\n  tip.style.top=(\n    box.bottom+window.scrollY+8\n  )+"px";\n\n  document.body.style.paddingBottom=(\n    tip.offsetHeight+30\n  )+"px";\n\n  if(scroll){\n    const rect=tip.getBoundingClientRect();\n\n    if(\n      rect.bottom>window.innerHeight||\n      rect.top<0\n    ){\n      tip.scrollIntoView({\n        block:"nearest",\n        behavior:window.matchMedia(\n          "(prefers-reduced-motion: reduce)"\n        ).matches\n          ?"auto"\n          :"smooth"\n      });\n    }\n  }\n}\n\nfunction about(id,pin){\n  clearTimeout(hideTimer);\n  active={type:"about",id:id};\n  pinned=pin;\n\n  resetTip();\n\n  text(\n    tip,\n    "strong",\n    "About criterion attribution"\n  );\n\n  text(tip,"div",data.dates,"micro");\n  rule();\n\n  line("Attributed prize",money(data.total));\n  line("Criterion matches",number(data.valid));\n  line("Missing prize",number(data.missing));\n  line("Invalid prize",number(data.invalid));\n  line("Invalid race date",number(data.invalid_dates));\n\n  text(\n    tip,\n    "div",\n    "Each checked criterion receives the full saved checklist prize once. Criteria overlap: attributed prizes and criterion matches can count the same checklist more than once. Shares use the sum of selected criterion totals, not unique race prizes. Invalid-date matches cannot be assigned to a period. Uses your saved checklist prizes and race dates, "+\n    "across all finishing places. Review filters do not apply. "+\n    "Zero prizes are valid; missing, negative and non-finite "+\n    "prizes are excluded. These totals are not calculated "+\n    "jockey fees, trainer fees or ownership payout shares. "+\n    "Missing reference names are not selectable. "+\n    "A calendar-year period includes January–December; "+\n    "rolling periods end in the selected month.",\n    "note"\n  );\n\n  highlight();\n  place(pin);\n}\n\nfunction barDetails(entityIndex,venueIndex,pin){\n  clearTimeout(hideTimer);\n\n  const entry=entries.get(entityIndex);\n\n  if(!entry){\n    return;\n  }\n\n  const name=data.entities[entityIndex];\n  const total=totals.get(name)||0;\n\n  const row=venueIndex===null\n    ?null\n    :matrix.get(name).get(data.venues[venueIndex]);\n\n  active={\n    type:"bar",\n    ei:entityIndex,\n    vi:venueIndex\n  };\n\n  pinned=pin;\n  resetTip();\n\n  text(tip,"strong",name);\n  text(tip,"div",data.dates,"micro");\n  rule();\n\n  if(venueIndex!==null){\n    line("Venue",data.venues[venueIndex]);\n    line("Venue prize",money(row?row.prize:0));\n\n    line(\n      "Share of criterion total",\n      percent(\n        total>0\n          ?(row?row.prize:0)/total\n          :0\n      )\n    );\n\n    line(\n      "Criterion matches",\n      number(row?row.checklists:0)\n    );\n\n    rule();\n  }\n\n  line("Criterion total",money(total));\n\n  line(\n    "Share of attributed total",\n    percent(\n      data.total>0\n        ?total/data.total\n        :0\n    )\n  );\n\n  if(venueIndex===null){\n    line(\n      "Criterion matches",\n      number(\n        Array.from(\n          matrix.get(name).values()\n        ).reduce(\n          (sum,item)=>sum+item.checklists,\n          0\n        )\n      )\n    );\n\n    if(data.venues.length){\n      const table=document.createElement("table");\n      table.className="breakdown";\n\n      const head=document.createElement("tr");\n\n      ["Venue","Prize (JPY)","Records"].forEach(value=>{\n        text(head,"th",value);\n      });\n\n      table.appendChild(head);\n\n      data.venues.forEach(venue=>{\n        const record=matrix.get(name).get(venue);\n        const tableRow=document.createElement("tr");\n\n        text(tableRow,"td",venue);\n\n        text(\n          tableRow,\n          "td",\n          number(record?record.prize:0)\n        );\n\n        text(\n          tableRow,\n          "td",\n          number(record?record.checklists:0)\n        );\n\n        table.appendChild(tableRow);\n      });\n\n      tip.appendChild(table);\n\n    }else{\n      text(\n        tip,\n        "div",\n        "No valid prize values were recorded for this selection.",\n        "note"\n      );\n    }\n  }\n\n  highlight();\n  place(pin);\n}\n\nfunction laterHide(){\n  if(!pinned){\n    clearTimeout(hideTimer);\n    hideTimer=setTimeout(hide,180);\n  }\n}\n\nfunction svgElement(svg,tag,attributes,value){\n  const node=document.createElementNS(ns,tag);\n\n  Object.entries(attributes).forEach(([key,item])=>{\n    node.setAttribute(key,String(item));\n  });\n\n  if(value!==undefined){\n    node.textContent=value;\n  }\n\n  svg.appendChild(node);\n  return node;\n}\n\nfunction bindSegment(node,entityIndex,venueIndex){\n  node.setAttribute("tabindex","0");\n  node.setAttribute("role","button");\n  node.classList.add("segment");\n\n  node.setAttribute(\n    "aria-label",\n    data.entities[entityIndex]+", "+\n    (\n      venueIndex===null\n        ?"all venues"\n        :data.venues[venueIndex]\n    )+", show prize details"\n  );\n\n  node.addEventListener("click",()=>{\n    barDetails(entityIndex,venueIndex,true);\n  });\n\n  node.addEventListener("keydown",event=>{\n    if(\n      event.key==="Enter"||\n      event.key===" "\n    ){\n      event.preventDefault();\n      barDetails(entityIndex,venueIndex,true);\n    }\n  });\n\n  node.addEventListener("pointerenter",event=>{\n    if(\n      event.pointerType==="mouse"&&\n      !pinned\n    ){\n      barDetails(entityIndex,venueIndex,false);\n    }\n  });\n\n  node.addEventListener("pointerleave",laterHide);\n\n  node.addEventListener("focus",()=>{\n    if(!pinned){\n      barDetails(entityIndex,venueIndex,false);\n    }\n  });\n\n  node.addEventListener("blur",laterHide);\n}\n\nfunction paint(){\n  const axis=byId("axis");\n  const width=Math.max(\n    240,\n    axis.clientWidth||700\n  );\n\n  axis.replaceChildren();\n  axis.setAttribute(\n    "viewBox",\n    "0 0 "+width+" 28"\n  );\n\n  [0,maximum/2,maximum].forEach((value,index)=>{\n    svgElement(\n      axis,\n      "text",\n      {\n        x:(value/maximum)*width,\n        y:19,\n        fill:"#8398b8",\n        "font-size":10,\n        "text-anchor":index===0\n          ?"start"\n          :index===2\n            ?"end"\n            :"middle"\n      },\n      new Intl.NumberFormat(\n        undefined,\n        {\n          notation:"compact",\n          maximumFractionDigits:1\n        }\n      ).format(value)\n    );\n  });\n\n  entries.forEach((entry,entityIndex)=>{\n    entry.svg.replaceChildren();\n    entry.segments=new Map();\n\n    const width=Math.max(\n      240,\n      entry.svg.clientWidth||700\n    );\n\n    entry.svg.setAttribute(\n      "viewBox",\n      "0 0 "+width+" 34"\n    );\n\n    const hit=svgElement(\n      entry.svg,\n      "rect",\n      {\n        x:0,\n        y:0,\n        width:width,\n        height:34,\n        rx:5,\n        fill:"#0c1526"\n      }\n    );\n\n    bindSegment(\n      hit,\n      entityIndex,\n      null\n    );\n\n    let offset=0;\n    const name=data.entities[entityIndex];\n\n    data.venues.forEach((venue,venueIndex)=>{\n      const row=matrix.get(name).get(venue);\n      const value=row?row.prize:0;\n\n      if(value>0){\n        const rect=svgElement(\n          entry.svg,\n          "rect",\n          {\n            x:(offset/maximum)*width,\n            y:3,\n            width:(value/maximum)*width,\n            height:28,\n            fill:color(venueIndex),\n            stroke:"none",\n            "stroke-width":2\n          }\n        );\n\n        entry.segments.set(\n          venueIndex,\n          rect\n        );\n\n        bindSegment(\n          rect,\n          entityIndex,\n          venueIndex\n        );\n      }\n\n      offset+=value;\n    });\n  });\n\n  highlight();\n\n  if(active&&!tip.hidden){\n    place(false);\n  }\n}\n\nfunction render(){\n  byId("rows").replaceChildren();\n  entries=new Map();\n\n  const start=page*pageSize;\n\n  const end=Math.min(\n    data.entities.length,\n    start+pageSize\n  );\n\n  for(\n    let entityIndex=start;\n    entityIndex<end;\n    entityIndex++\n  ){\n    const row=document.createElement("section");\n    const head=document.createElement("div");\n    const name=document.createElement("button");\n    const total=document.createElement("span");\n    const svg=document.createElementNS(ns,"svg");\n\n    row.className="bar-row";\n    head.className="row-head";\n\n    name.type="button";\n    name.className="name";\n\n    text(\n      name,\n      "span",\n      String(entityIndex+1).padStart(2,"0"),\n      "rank"\n    );\n\n    text(\n      name,\n      "span",\n      data.entities[entityIndex],\n      "entity-name"\n    );\n\n    name.addEventListener("click",()=>{\n      barDetails(entityIndex,null,true);\n    });\n\n    total.className="row-total";\n    total.textContent=money(\n      totals.get(data.entities[entityIndex])||0\n    );\n\n    head.append(name,total);\n\n    svg.classList.add("bar");\n    svg.setAttribute("role","group");\n\n    svg.setAttribute(\n      "aria-label",\n      data.entities[entityIndex]+" prize by venue"\n    );\n\n    row.append(head,svg);\n    byId("rows").appendChild(row);\n\n    entries.set(\n      entityIndex,\n      {\n        svg:svg,\n        segments:new Map()\n      }\n    );\n  }\n\n  const pages=Math.max(\n    1,\n    Math.ceil(data.entities.length/pageSize)\n  );\n\n  byId("page").textContent=\n    (page+1)+" / "+pages;\n\n  byId("range").textContent=\n    "Showing "+(start+1)+"–"+end+\n    " of "+data.entities.length+\n    "  ·  Same prize scale across views";\n\n  ["previous","previousBottom"].forEach(id=>{\n    byId(id).disabled=page===0;\n  });\n\n  ["next","nextBottom"].forEach(id=>{\n    byId(id).disabled=page>=pages-1;\n  });\n\n  paint();\n}\n\nfunction move(amount){\n  hide();\n\n  page=Math.max(\n    0,\n    Math.min(\n      Math.ceil(data.entities.length/pageSize)-1,\n      page+amount\n    )\n  );\n\n  render();\n  window.scrollTo({top:0});\n}\n\n["previous","previousBottom"].forEach(id=>{\n  byId(id).addEventListener("click",()=>{\n    move(-1);\n  });\n});\n\n["next","nextBottom"].forEach(id=>{\n  byId(id).addEventListener("click",()=>{\n    move(1);\n  });\n});\n\nbyId("pageSize").addEventListener("change",event=>{\n  hide();\n  pageSize=Number(event.target.value);\n  page=0;\n  render();\n});\n\n[\n  "about",\n  "quality",\n  "kpiTotal",\n  "kpiRecords",\n  "kpiNames",\n  "kpiVenues"\n].forEach(id=>{\n  const item=byId(id);\n\n  item.addEventListener("click",()=>{\n    about(id,true);\n  });\n\n  item.addEventListener("pointerenter",event=>{\n    if(\n      event.pointerType==="mouse"&&\n      !pinned\n    ){\n      about(id,false);\n    }\n  });\n\n  item.addEventListener(\n    "pointerleave",\n    laterHide\n  );\n});\n\ntip.addEventListener("pointerenter",()=>{\n  clearTimeout(hideTimer);\n});\n\ntip.addEventListener(\n  "pointerleave",\n  laterHide\n);\n\ndocument.addEventListener("pointerdown",event=>{\n  if(\n    !tip.hidden&&\n    !tip.contains(event.target)&&\n    !event.target.closest(\n      ".bar-row,.metric,#about,#quality"\n    )\n  ){\n    hide();\n  }\n});\n\ndocument.addEventListener("keydown",event=>{\n  if(event.key==="Escape"){\n    hide();\n  }\n});\n\nlet resizeTimer;\n\nwindow.addEventListener("resize",()=>{\n  clearTimeout(resizeTimer);\n  resizeTimer=setTimeout(paint,100);\n});\n\nrender();\n</script>\n</body>\n</html>'
    components.html(html.replace('__MPD_DATA__', payload, 1), height=880, scrolling=True)

# HORSE_CHECKLIST_LEFT_MENU_V1
def _hcm_select_page(state_key, page):
    st.session_state[state_key] = page

def _hcm_menu(label, options, index=0, format_func=str, key=None, *, disabled=False, **kwargs):
    pages = list(options)
    if not pages:
        return None
    state_key = key or 'app_navigation_page'
    default_index = 0 if index is None else int(index)
    if not 0 <= default_index < len(pages):
        default_index = 0
    active = st.session_state.get(state_key, pages[default_index])
    if active not in pages:
        active = pages[default_index]
    st.session_state[state_key] = active
    css = '\n    <style>\n    .st-key-hc_left_menu {\n        gap: 0.3rem !important;\n    }\n\n    .st-key-hc_left_menu button {\n        width: 100% !important;\n        min-height: 44px !important;\n        justify-content: flex-start !important;\n        text-align: left !important;\n        padding: 0.65rem 0.85rem !important;\n        border-radius: 10px !important;\n        box-shadow: none;\n        transition:\n            background-color 120ms ease,\n            border-color 120ms ease;\n    }\n\n    .st-key-hc_left_menu button p {\n        width: 100%;\n        margin: 0;\n        text-align: left !important;\n        font-size: 0.875rem !important;\n        font-weight: 500 !important;\n        line-height: 1.35 !important;\n        color: inherit !important;\n        overflow-wrap: anywhere;\n    }\n\n    .st-key-hc_left_menu button[kind="secondary"],\n    .st-key-hc_left_menu button[data-testid="stBaseButton-secondary"] {\n        background: transparent !important;\n        border: 1px solid transparent !important;\n        color: inherit !important;\n    }\n\n    .st-key-hc_left_menu button[kind="secondary"]:hover:not(:disabled),\n    .st-key-hc_left_menu button[data-testid="stBaseButton-secondary"]:hover:not(:disabled) {\n        background: rgba(128, 145, 172, 0.12) !important;\n        border-color: rgba(128, 145, 172, 0.2) !important;\n    }\n\n    .st-key-hc_left_menu button[kind="primary"],\n    .st-key-hc_left_menu button[data-testid="stBaseButton-primary"] {\n        background: linear-gradient(\n            110deg,\n            #234d8b,\n            #1d3c6b\n        ) !important;\n        border: 1px solid #4774b4 !important;\n        color: #f5f8ff !important;\n        box-shadow: inset 3px 0 0 #a7c7ff !important;\n    }\n\n    .st-key-hc_left_menu button[kind="primary"] p,\n    .st-key-hc_left_menu button[data-testid="stBaseButton-primary"] p {\n        font-weight: 650 !important;\n    }\n\n    .st-key-hc_left_menu button:focus-visible {\n        outline: 2px solid #7daaff !important;\n        outline-offset: 2px !important;\n    }\n\n    .st-key-hc_left_menu button:disabled {\n        opacity: 0.45;\n    }\n\n    @media (prefers-reduced-motion: reduce) {\n        .st-key-hc_left_menu button {\n            transition: none !important;\n        }\n    }\n    </style>\n    '
    formatter = format_func or str
    with st.sidebar.container():
        st.markdown(css, unsafe_allow_html=True)
        with st.container(key='hc_left_menu'):
            for position, page in enumerate(pages):
                st.button(str(formatter(page)), key=f'hc_menu_{state_key}_{position}', type='primary' if page == active else 'secondary', disabled=disabled, width='stretch', on_click=_hcm_select_page, args=(state_key, page))
    return active

# SAVED_FILTER_PAGE_NUMBER_STATE_FIX_V1

def _sfi_page_number_input(*args, **kwargs):
    import inspect
    import math

    bound = inspect.signature(
        st.number_input
    ).bind_partial(*args, **kwargs)

    key = bound.arguments.get("key")

    if key is not None and key in st.session_state:
        minimum = bound.arguments.get("min_value")
        maximum = bound.arguments.get("max_value")

        fallback = bound.arguments.get(
            "value",
            minimum,
        )

        if fallback is None or fallback == "min":
            fallback = (
                minimum
                if minimum is not None
                else 1
            )

        def page_number(value, default):
            try:
                if isinstance(value, bool):
                    raise ValueError(
                        "Boolean page number"
                    )

                number = float(value)

                if not math.isfinite(number):
                    raise ValueError(
                        "Non-finite page number"
                    )

                return int(number)

            except (
                TypeError,
                ValueError,
                OverflowError,
            ):
                return int(default)

        current = st.session_state[key]

        normalized = page_number(
            current,
            fallback,
        )

        if minimum is not None:
            normalized = max(
                int(minimum),
                normalized,
            )

        if maximum is not None:
            normalized = min(
                int(maximum),
                normalized,
            )

        # Normalize only before the widget is instantiated.
        if (
            type(current) is not int
            or current != normalized
        ):
            st.session_state[key] = normalized

        # Session State owns the current value.
        # Explicit None avoids declaring a competing default.
        # Simply omitting value would leave the implicit "min" default.
        bound.arguments["value"] = None

    return st.number_input(
        *bound.args,
        **bound.kwargs,
    )

# SHIN2_USER_ADMIN_V1
_SHIN2_ADMIN_PAGE = "User Administration"


def _shin2_is_admin(conn):
    owner_id = st.session_state.get("user_id")
    if not st.session_state.get("logged_in") or owner_id is None:
        return False

    return conn.execute(
        "SELECT 1 FROM users WHERE id = ? AND username COLLATE BINARY = ?",
        (owner_id, "shin2"),
    ).fetchone() is not None


def _shin2_admin_options(options):
    from contextlib import closing

    pages = list(options)
    with closing(get_db_connection()) as conn:
        allowed = _shin2_is_admin(conn)

    if allowed:
        pages.append(_SHIN2_ADMIN_PAGE)
    elif st.session_state.get("app_navigation_page") == _SHIN2_ADMIN_PAGE:
        st.session_state.pop("app_navigation_page", None)
    return pages


def _shin2_issue_invitation():
    from contextlib import closing
    import secrets

    with closing(get_db_connection()) as conn, conn:
        if not _shin2_is_admin(conn):
            raise PermissionError("Administrator access required.")

        for _ in range(5):
            code = secrets.token_urlsafe(24)
            result = conn.execute(
                "INSERT INTO invitation_codes (code, used) VALUES (?, 0) "
                "ON CONFLICT(code) DO NOTHING",
                (code,),
            )
            if result.rowcount == 1:
                return code

    raise RuntimeError("Could not generate a unique invitation code. Try again.")


def _shin2_create_user(username, display_name, password):
    from contextlib import closing
    import bcrypt

    username = username.strip()
    display_name = display_name.strip()
    if not username or not display_name:
        raise ValueError("Enter both a username and a display name.")
    if len(username) > 64 or len(display_name) > 120:
        raise ValueError("Use at most 64 characters for the username and 120 for the display name.")
    if any(ord(char) < 32 or ord(char) == 127 for char in username + display_name):
        raise ValueError("Username and display name cannot contain control characters.")
    if username.casefold() == "shin2":
        raise ValueError("That username is reserved.")

    password_bytes = password.encode("utf-8")
    if len(password) < 12 or len(password_bytes) > 72 or "\x00" in password:
        raise ValueError("Use at least 12 characters and at most 72 UTF-8 bytes, with no null characters.")

    with closing(get_db_connection()) as conn, conn:
        if not _shin2_is_admin(conn):
            raise PermissionError("Administrator access required.")

        hashed = bcrypt.hashpw(password_bytes, bcrypt.gensalt()).decode("ascii")
        result = conn.execute(
            "INSERT INTO users (username, display_name, password) VALUES (?, ?, ?) "
            "ON CONFLICT(username) DO NOTHING",
            (username, display_name, hashed),
        )
        if result.rowcount != 1:
            raise ValueError("That username is already registered.")


def _shin2_render_user_admin():
    from contextlib import closing
    import sqlite3

    with closing(get_db_connection()) as conn:
        if not _shin2_is_admin(conn):
            st.error("Administrator access required.")
            return

    st.header(_SHIN2_ADMIN_PAGE)
    invitation_tab, account_tab = st.tabs(["Invitation codes", "Create user"])

    with invitation_tab:
        st.caption("Each code can be used once on the Register tab.")
        if st.button("Issue invitation code", key="shin2_issue_invitation"):
            try:
                code = _shin2_issue_invitation()
            except (PermissionError, RuntimeError) as error:
                st.error(str(error))
            except sqlite3.Error:
                st.error("The invitation code could not be saved. Try again.")
            else:
                st.success("Invitation code issued. Copy it now; it is shown only on this run.")
                st.code(code, language=None)

    with account_tab:
        st.caption("Accounts created here sign in directly on the Login tab.")
        with st.form("shin2_create_user", clear_on_submit=True):
            username = st.text_input("Username")
            display_name = st.text_input("Display name")
            password = st.text_input("Password", type="password")
            confirm = st.text_input("Confirm password", type="password")
            submit = st.form_submit_button("Create user")

        if submit:
            if password != confirm:
                st.error("The passwords do not match.")
                return
            try:
                _shin2_create_user(username, display_name, password)
            except (PermissionError, ValueError) as error:
                st.error(str(error))
            except sqlite3.Error:
                st.error("The account could not be saved. Try again.")
            else:
                st.success("Account created. The user can now sign in without an invitation code.")

# HORSE_PROFILE_TEMPLATES_V1

# HORSE_TEMPLATE_BREEDING_FARM_V1
_HT_FIELDS = {'horse': ('Horse', 'horses', 'horse_name'), 'horse_owner': ('Horse owner', 'horse_owners', 'horse_owner_name'), 'breeding_farm': ('Breeding farm', 'breeding_farms', 'breeding_farm_name'), 'stallion': ('Stallion', 'stallions', 'stallion_name'), 'broodmare_sire': ('Broodmare sire', 'stallions', 'stallion_name'), 'trainer': ('Trainer', 'trainers', 'trainer_name'), 'breeding_region': ('Breeding region (産地)', 'breeding_regions', 'breeding_region_name')}



def _ht_owner():
    owner = st.session_state.get("user_id")
    if not st.session_state.get("logged_in") or owner is None:
        raise PermissionError("Sign in to use horse templates.")
    return owner


def _ht_schema(conn):
    conn.execute('\n        CREATE TABLE IF NOT EXISTS horse_profile_templates (\n            id INTEGER PRIMARY KEY AUTOINCREMENT,\n            owner_id INTEGER NOT NULL,\n            horse_id INTEGER NOT NULL,\n            horse_owner_id INTEGER,\n            stallion_id INTEGER,\n            broodmare_sire_id INTEGER,\n            trainer_id INTEGER,\n            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,\n            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,\n            UNIQUE(owner_id, horse_id),\n            FOREIGN KEY(owner_id) REFERENCES users(id),\n            FOREIGN KEY(horse_id) REFERENCES horses(id),\n            FOREIGN KEY(horse_owner_id) REFERENCES horse_owners(id),\n            FOREIGN KEY(stallion_id) REFERENCES stallions(id),\n            FOREIGN KEY(broodmare_sire_id) REFERENCES stallions(id),\n            FOREIGN KEY(trainer_id) REFERENCES trainers(id)\n        )\n    ')
    import sqlite3
    columns = {row['name'] for row in conn.execute('PRAGMA table_info(horse_profile_templates)')}
    if 'breeding_farm_id' not in columns:
        try:
            conn.execute('ALTER TABLE horse_profile_templates ADD COLUMN breeding_farm_id INTEGER REFERENCES breeding_farms(id)')
        except sqlite3.OperationalError:
            columns = {row['name'] for row in conn.execute('PRAGMA table_info(horse_profile_templates)')}
            if 'breeding_farm_id' not in columns:
                raise

    _br_schema(conn)


def _ht_names(conn, owner, profile):
    result = {}

    for field, (_, table, column) in _HT_FIELDS.items():
        row = conn.execute(
            f'SELECT "{column}" AS name FROM "{table}" '
            'WHERE id = ? AND owner_id = ?',
            (profile.get(field + "_id"), owner),
        ).fetchone()

        result[field] = (
            str(row["name"]).strip()
            if row and row["name"]
            else ""
        )

    return result


def _ht_reference(conn, owner, field, name):
    name = str(name or "").strip()

    if not name:
        if field == "horse":
            raise ValueError(
                "Choose a horse or enter a new horse name."
            )
        return None

    _, table, column = _HT_FIELDS[field]

    rows = conn.execute(
        f'SELECT id, "{column}" AS name FROM "{table}" '
        'WHERE owner_id = ? ORDER BY id',
        (owner,),
    ).fetchall()

    for row in rows:
        if (
            str(row["name"]).strip().casefold()
            == name.casefold()
        ):
            return row["id"]

    return conn.execute(
        f'INSERT INTO "{table}" '
        f'(owner_id, "{column}") VALUES (?, ?)',
        (owner, name),
    ).lastrowid


@_br_ht_save
def _ht_save(values, template_id=None):
    from contextlib import closing

    owner = _ht_owner()

    with closing(get_db_connection()) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        _ht_schema(conn)

        if template_id is not None:
            existing = conn.execute(
                "SELECT 1 FROM horse_profile_templates "
                "WHERE id=? AND owner_id=?",
                (template_id, owner),
            ).fetchone()

            if existing is None:
                raise ValueError(
                    "This horse template is no longer available."
                )

        fields = list(_HT_FIELDS)

        ids = {
            field: _ht_reference(
                conn,
                owner,
                field,
                values.get(field),
            )
            for field in fields
        }

        duplicate = conn.execute(
            "SELECT id FROM horse_profile_templates "
            "WHERE owner_id=? AND horse_id=?",
            (owner, ids["horse"]),
        ).fetchone()

        if duplicate and duplicate["id"] != template_id:
            raise ValueError(
                "This horse already has a template. "
                "Select that template to edit it."
            )

        columns = [
            field + "_id"
            for field in fields
        ]

        args = tuple(
            ids[field]
            for field in fields
        )

        if template_id is None:
            placeholders = ", ".join(
                "?"
                for _ in range(len(columns) + 1)
            )

            return conn.execute(
                "INSERT INTO horse_profile_templates ("
                + ", ".join(columns + ["owner_id"])
                + ") VALUES ("
                + placeholders
                + ")",
                (*args, owner),
            ).lastrowid

        assignments = ", ".join(
            column + "=?"
            for column in columns
        )

        conn.execute(
            "UPDATE horse_profile_templates SET "
            + assignments
            + ", updated_at=CURRENT_TIMESTAMP "
            "WHERE id=? AND owner_id=?",
            (*args, template_id, owner),
        )

        return template_id



def _ht_delete(template_id):
    from contextlib import closing

    owner = _ht_owner()

    with closing(get_db_connection()) as conn, conn:
        _ht_schema(conn)

        result = conn.execute(
            "DELETE FROM horse_profile_templates "
            "WHERE id = ? AND owner_id = ?",
            (template_id, owner),
        )

        if result.rowcount != 1:
            raise ValueError(
                "This horse template is no longer available."
            )


def _ht_reference_input(label, existing_options, *, key):
    import inspect

    if (
        "accept_new_options"
        not in inspect.signature(st.selectbox).parameters
    ):
        st.error(
            "Horse templates require Streamlit selectbox "
            "support for accept_new_options. Update Streamlit."
        )
        st.stop()

    names = list(
        dict.fromkeys(
            str(value).strip()
            for value in existing_options[1:]
            if value is not None
            and str(value).strip()
        )
    )

    selected = st.selectbox(
        label,
        names,
        index=None,
        key=key,
        accept_new_options=True,
        placeholder="Choose an existing name or type a new one",
        help="New names are registered when you save.",
    )

    return (
        str(selected).strip()
        if selected is not None
        else ""
    )


def _ht_horse_input(label, existing_options, *, key, target_keys):
    from contextlib import closing
    owner = _ht_owner()
    selected = _ht_reference_input(label, existing_options, key=key)
    profile = None
    with closing(get_db_connection()) as conn, conn:
        _ht_schema(conn)
        if selected:
            horses = conn.execute('SELECT id, horse_name FROM horses WHERE owner_id=? ORDER BY id', (owner,))
            for horse in horses:
                if str(horse['horse_name']).strip().casefold() == selected.casefold():
                    row = conn.execute('SELECT * FROM horse_profile_templates WHERE owner_id=? AND horse_id=?', (owner, horse['id'])).fetchone()
                    if row:
                        profile = _ht_names(conn, owner, dict(row))
                    break
    last_key = f'ht_last_horse_{owner}'
    previous = st.session_state.get(last_key)
    current = (key, selected.casefold())
    reload = False
    if profile is not None:
        reload = st.button('Apply horse template', key=f'{key}_apply_horse_template', help='Reload the saved owner, breeding farm, stallion, broodmare sire and trainer into this draft only.')
    if previous != current or reload:
        if profile is not None:
            for field, widget_key in target_keys.items():
                st.session_state[widget_key] = profile[field] or None
        elif previous is not None and previous[1] != current[1]:
            for widget_key in target_keys.values():
                st.session_state[widget_key] = None
        st.session_state[last_key] = current
    return selected



def _ht_menu_options(options):
    pages = list(options)

    if "Horse Templates" not in pages:
        pages.append("Horse Templates")

    return pages


def _ht_page():
    from contextlib import closing
    import sqlite3

    owner = _ht_owner()
    prefix = f"horse_templates_{owner}_"

    st.header("Horse Templates")

    message = st.session_state.pop(
        prefix + "message", None
    )

    if message:
        st.success(message)

    with closing(get_db_connection()) as conn, conn:
        _ht_schema(conn)

        profiles = {
            row["id"]: dict(row)
            for row in conn.execute(
                "SELECT t.*, h.horse_name "
                "FROM horse_profile_templates t "
                "LEFT JOIN horses h "
                "ON h.id=t.horse_id "
                "AND h.owner_id=t.owner_id "
                "WHERE t.owner_id=? "
                "ORDER BY h.horse_name COLLATE NOCASE, t.id",
                (owner,),
            ).fetchall()
        }

        choices = {}

        for field, (_, table, column) in _HT_FIELDS.items():
            choices[field] = [
                row["name"]
                for row in conn.execute(
                    f'SELECT "{column}" AS name '
                    f'FROM "{table}" WHERE owner_id=? '
                    f'ORDER BY "{column}" COLLATE NOCASE',
                    (owner,),
                ).fetchall()
            ]

    revision = st.session_state.get(
        prefix + "revision", 0
    )

    select_key = prefix + f"select_{revision}"

    if select_key not in st.session_state:
        initial_selection = st.session_state.get(
            prefix + "selected_id"
        )

        st.session_state[select_key] = (
            initial_selection
            if initial_selection in profiles
            else None
        )

    selected = st.selectbox(
        "Template",
        [None] + list(profiles),
        index=None,
        key=select_key,
        format_func=lambda item: (
            "Create new template"
            if item is None
            else (
                profiles[item]["horse_name"]
                or f"Missing horse #{profiles[item]['horse_id']}"
            )
        ),
        placeholder="Create new template",
    )

    st.session_state[prefix + "selected_id"] = selected

    initial = {
        field: ""
        for field in _HT_FIELDS
    }

    if selected is not None:
        with closing(get_db_connection()) as conn:
            initial = _ht_names(
                conn, owner, profiles[selected]
            )

    token = f"{revision}_{selected}"

    with st.form(prefix + "form_" + token):
        values = {}

        for field, (label, _, _) in _HT_FIELDS.items():
            field_key = (
                prefix + token + "_" + field
            )

            if field_key not in st.session_state:
                st.session_state[field_key] = (
                    initial[field] or None
                )

            values[field] = _ht_reference_input(
                label,
                ["No selection"] + choices[field],
                key=field_key,
            )

        save = st.form_submit_button(
            "Save template",
            type="primary",
        )

    if save:
        try:
            template_id = _ht_save(
                values, selected
            )

        except ValueError as error:
            st.error(str(error))

        except sqlite3.Error:
            st.error(
                "Could not save the template. "
                "No partial changes were committed."
            )

        else:
            st.session_state[
                prefix + "selected_id"
            ] = template_id

            st.session_state[
                prefix + "revision"
            ] = revision + 1

            st.session_state[prefix + "message"] = (
                "Horse template saved. "
                "Existing checklists were not changed."
            )

            st.rerun()

    if selected is not None:
        confirmed = st.checkbox(
            "Confirm template deletion",
            key=prefix + "delete_confirm_" + token,
            help=(
                "Deletes only this template. "
                "Registered horses, reference names "
                "and existing checklists are kept."
            ),
        )

        if st.button(
            "Delete template",
            key=prefix + "delete_" + token,
            disabled=not confirmed,
        ):
            try:
                _ht_delete(selected)

            except ValueError as error:
                st.error(str(error))

            except sqlite3.Error:
                st.error(
                    "Could not delete the template."
                )

            else:
                st.session_state[
                    prefix + "selected_id"
                ] = None

                st.session_state[
                    prefix + "revision"
                ] = revision + 1

                st.session_state[prefix + "message"] = (
                    "Horse template deleted. "
                    "Existing checklists were kept."
                )

                st.rerun()

# HORSE_TEMPLATE_CHECKLIST_PICKER_V1

def _htc_load(owner_id, template_id, target_keys):
    from contextlib import closing
    import sqlite3

    try:
        if _ht_owner() != owner_id:
            raise PermissionError(
                "Sign in again before loading a horse template."
            )

        if set(target_keys) != set(_HT_FIELDS):
            raise ValueError(
                "The horse-template fields and checklist "
                "loader do not match."
            )

        with closing(get_db_connection()) as conn, conn:
            _ht_schema(conn)

            row = conn.execute(
                "SELECT * FROM horse_profile_templates "
                "WHERE id=? AND owner_id=?",
                (template_id, owner_id),
            ).fetchone()

            if row is None:
                raise ValueError(
                    "This horse template is no longer available."
                )

            names = _ht_names(
                conn,
                owner_id,
                dict(row),
            )

        if not names.get("horse"):
            raise ValueError(
                "The template's horse is no longer registered. "
                "Edit the template first."
            )

        # Resolve all values before changing any draft fields.
        updates = {
            target_keys[field]: names.get(field) or None
            for field in _HT_FIELDS
        }

        # This callback runs before widgets are rendered on rerun.
        for key, value in updates.items():
            st.session_state[key] = value

        # Keep the existing automatic horse-default loader in sync.
        st.session_state[
            f"ht_last_horse_{owner_id}"
        ] = (
            target_keys["horse"],
            names["horse"].casefold(),
        )

        st.session_state[
            f"htc_notice_{owner_id}"
        ] = "Horse template loaded."

    except (PermissionError, ValueError) as error:
        st.session_state[
            f"htc_error_{owner_id}"
        ] = str(error)

    except sqlite3.Error:
        st.session_state[
            f"htc_error_{owner_id}"
        ] = (
            "Could not load the horse template. Try again."
        )


def _htc_checklist_loader(owner_id, target_keys):
    from contextlib import closing

    if _ht_owner() != owner_id:
        st.error(
            "Administrator or other-user templates "
            "cannot be loaded into this account."
        )
        return

    notice = st.session_state.pop(
        f"htc_notice_{owner_id}",
        None,
    )

    error = st.session_state.pop(
        f"htc_error_{owner_id}",
        None,
    )

    if notice:
        st.success(notice)

    if error:
        st.error(error)

    with st.expander(
        "Load Horse Template",
        expanded=False,
    ):
        with closing(get_db_connection()) as conn, conn:
            _ht_schema(conn)

            rows = conn.execute(
                "SELECT t.id, h.horse_name "
                "FROM horse_profile_templates t "
                "JOIN horses h "
                "ON h.id=t.horse_id "
                "AND h.owner_id=t.owner_id "
                "WHERE t.owner_id=? "
                "ORDER BY h.horse_name COLLATE NOCASE, t.id",
                (owner_id,),
            ).fetchall()

        if not rows:
            st.info(
                "Create a horse template "
                "from the Horse Templates menu."
            )
            return

        lookup = {
            row["id"]: str(row["horse_name"])
            for row in rows
        }

        prefix = (
            f"htc_picker_{owner_id}_"
            f"{target_keys['horse']}"
        )

        select_key = prefix + "_selection"

        if (
            select_key in st.session_state
            and st.session_state[select_key] not in lookup
        ):
            st.session_state[select_key] = None

        selected = st.selectbox(
            "Horse template",
            [None] + list(lookup),
            index=None,
            key=select_key,
            format_func=lambda item: (
                "(Select a template)"
                if item is None
                else lookup[item]
            ),
            placeholder="Select a saved horse template",
        )

        st.caption(
            "Load fills horse details only. "
            "It does not save a checklist."
        )

        st.button(
            "Load Horse Template",
            key=prefix + "_load",
            disabled=selected is None,
            on_click=_htc_load,
            args=(
                owner_id,
                selected,
                target_keys,
            ),
        )

# CHECKLIST_REVIEW_IMPLEMENTATION_20261125_V1

def _crp_number(value):
    import math
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, str):
        value = value.strip().replace(",", "").replace("¥", "").replace("￥", "")
        if value.upper().startswith("JPY"):
            value = value[3:].strip()
    try:
        result = float(value)
        return result if math.isfinite(result) else None
    except (TypeError, ValueError, OverflowError):
        return None


def _crp_review_table(data, **kwargs):
    import pandas as pd
    frame = data.copy()
    config = dict(kwargs.pop("column_config", {}) or {})
    for column in frame.columns:
        if str(column).startswith("Prize"):
            frame[column] = pd.Series([_crp_number(v) for v in frame[column]], index=frame.index, dtype="float64")
            config[column] = st.column_config.NumberColumn(
                str(column), format="yen",
                help="Numeric JPY. Header sorting applies to this displayed page. Choose Show all to sort all filtered results.",
            )
    return st.dataframe(frame, column_config=config, **kwargs)


def _crp_pack(records, today):
    import math
    from collections import defaultdict, deque
    from datetime import datetime, timedelta
    daily = defaultdict(list)
    stats = {"records": len(records), "valid": 0, "missing": 0, "invalid": 0, "bad_date": 0, "future": 0}
    for entry in records:
        day = parse_race_date(entry.get("date_of_race"))
        if isinstance(day, datetime):
            day = day.date()
        if day is None:
            stats["bad_date"] += 1
            continue
        if day > today:
            stats["future"] += 1
            continue
        raw = entry.get("prize")
        if raw is None or isinstance(raw, str) and not raw.strip():
            stats["missing"] += 1
            continue
        prize = _crp_number(raw)
        if prize is None or prize < 0:
            stats["invalid"] += 1
            continue
        daily[day].append(prize)
        stats["valid"] += 1
    points = []
    window = deque()
    for day in sorted(daily):
        total = math.fsum(daily[day])
        count = len(daily[day])
        window.append((day, total, count))
        first = day-timedelta(days=27)
        while window and window[0][0] < first:
            window.popleft()
        window_total = math.fsum(row[1] for row in window)
        window_count = sum(row[2] for row in window)
        values = [total, total/count, window_total/window_count, window_total/len(window)]
        if not all(math.isfinite(v) for v in values):
            raise ValueError("Prize values exceed the supported chart range.")
        points.append({
            "date": day.isoformat(), "total": total, "count": count, "mean": total/count,
            "rolling_mean": window_total/window_count, "rolling_total": window_total/len(window),
            "window_count": window_count, "window_days": len(window),
        })
    stats["total"] = math.fsum(point["total"] for point in points)
    if not math.isfinite(stats["total"]):
        raise ValueError("Prize values exceed the supported chart range.")
    stats["latest"] = points[-1]["date"] if points else None
    stats["age"] = (today-parse_race_date(stats["latest"])).days if points else None
    stats["recent_count"] = sum(point["count"] for point in points if parse_race_date(point["date"]) >= today-timedelta(days=27))
    return {"points": points, "stats": stats}


# PRIZE_OVER_TIME_OPTIONAL_V1
def _crp_render_trend(owner_id, first_records, second_records=None, second_enabled=False):
    _crp_show_trend = st.checkbox('Show prize over time', value=False, key=f'review_prize_over_time_visible_{owner_id}')
    if not _crp_show_trend:
        return
    import json
    from datetime import datetime
    from zoneinfo import ZoneInfo
    import streamlit.components.v1 as components
    if not first_records and (not (second_enabled and second_records)):
        return
    today = datetime.now(ZoneInfo('Asia/Tokyo')).date()
    try:
        first = _crp_pack(first_records, today)
        first.update(name='First filter', color='#82b0ff')
        series = [first]
        if second_enabled:
            second = _crp_pack(second_records if second_records is not None else [], today)
            second.update(name='Second filter', color='#61d8bd')
            series.append(second)
    except (ValueError, OverflowError) as error:
        st.error(str(error))
        return
    if not any((item['points'] for item in series)):
        st.info('Prize trend: no dated, nonnegative prize values are available for the current conditions through today. Zero prizes are included; missing prizes are not treated as zero.')
        return
    payload = json.dumps({'series': series, 'today': today.isoformat()}, ensure_ascii=True, allow_nan=False)
    payload = payload.replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026')
    components.html(_CRP_HTML.replace('__CRP_DATA__', payload, 1), height=820, scrolling=True)



_CRP_HTML = r"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="dark">
<style>
:root{color-scheme:dark;--bg:#0c1322;--panel:#121e32;--line:#2b3a52;--text:#edf3ff;--muted:#a1b2cb}*{box-sizing:border-box}[hidden]{display:none!important}
html,body{margin:0;background:var(--bg);color:var(--text);font:13px/1.5 Inter,system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;font-variant-numeric:tabular-nums;-webkit-text-size-adjust:100%}body{padding:18px}
header{display:flex;justify-content:space-between;align-items:start;gap:12px}.eyebrow{font-size:10px;letter-spacing:.14em;color:#9abaff;font-weight:650}.title{font-size:22px;font-weight:650;letter-spacing:-.025em;margin:3px 0}.muted{color:var(--muted);font-size:11px}.cards{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;margin:16px 0}.card{border:1px solid var(--line);border-radius:12px;padding:12px;background:linear-gradient(135deg,#172640,#111c2f);min-height:88px}.value{font-size:21px;font-weight:650;letter-spacing:-.025em;margin:6px 0;overflow-wrap:anywhere}.small{font-size:11px;color:var(--muted)}
button{font:inherit;min-height:44px;padding:8px 12px;background:var(--panel);color:var(--text);border:1px solid var(--line);border-radius:9px;cursor:pointer;touch-action:manipulation}button:focus-visible{outline:2px solid #a9c4ff;outline-offset:2px}.controls{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap}.modes{display:flex;gap:4px}.mode[aria-pressed=true]{background:#284e82;border-color:#769ede}.mode{font-size:12px}.legend{display:flex;gap:12px;flex-wrap:wrap;margin:12px 0 5px}.legend span{font-size:11px}.dot{display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:5px}.hint{font-size:11px;color:var(--muted);margin:5px 0 10px}.plot{border:1px solid var(--line);border-radius:12px;background:var(--panel);padding:4px}svg{display:block;width:100%;height:350px;touch-action:pan-y pinch-zoom}#details{margin-top:12px;border:1px solid var(--line);border-radius:12px;padding:12px;background:var(--panel)}.detail-title{font-size:13px;font-weight:650;margin-bottom:8px}.detail-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}.scope{padding:0 6px}.scope-name{font-weight:600;margin-bottom:5px}.detail-row{display:flex;justify-content:space-between;gap:12px;font-size:11px;margin:3px 0}.detail-row span:first-child{color:var(--muted)}.detail-row span:last-child{text-align:right;overflow-wrap:anywhere}.method{border-top:1px solid var(--line);margin-top:12px;padding-top:12px;font-size:11px;color:var(--muted)}.method p{margin:6px 0}.footer{font-size:10px;color:var(--muted);margin-top:10px}#about{font-size:11px}#quality{margin-top:8px}
@media(max-width:520px){body{padding:12px}.title{font-size:19px}.cards{gap:6px}.card{padding:8px}.value{font-size:16px}.detail-grid{grid-template-columns:1fr;gap:10px}svg{height:320px}.modes button{padding:8px;font-size:11px}}
</style></head><body>
<header><div><div class="eyebrow">CONDITION MONITOR</div><div class="title">Prize over time</div><div class="muted">All matching records before pagination · race dates oldest to newest</div></div><button id="about" type="button" aria-expanded="false">About</button></header>
<div class="cards"><div class="card"><div class="small" id="focusLabel"></div><div class="value" id="prize"></div><div class="small">Recorded prize · selected scope</div></div><div class="card"><div class="small">Valid-prize checklists</div><div class="value" id="count"></div><div class="small" id="recent"></div></div><div class="card"><div class="small">Latest valid match</div><div class="value" id="latest"></div><div class="small" id="age"></div></div></div>
<div class="controls"><div class="modes" aria-label="Prize metric"><button type="button" class="mode" id="totalMode" aria-pressed="true">Daily total</button><button type="button" class="mode" id="meanMode" aria-pressed="false">Per checklist</button></div><span id="metricLabel" class="muted"></span></div>
<div id="legend" class="legend"></div><div class="hint">Solid: observed race-day value · Dashed: trailing 28-day trend · Tap or hover for values; arrow keys browse dates.</div>
<div class="plot"><svg id="chart" role="img" tabindex="0" aria-label="Matching checklist prizes by race date, oldest on the left and latest on the right"></svg></div>
<div id="details" role="status" aria-live="polite"></div>
<div id="method" class="method" hidden><p>Daily total adds valid saved prizes on each race date. Per checklist divides that total by the number of valid-prize checklists on that date, reducing the effect of changing record counts.</p><p>The dashed trend uses the 28 calendar days ending on each observed date, including that date. In Daily total view it is the average of recorded race-day totals in that window. In Per checklist view it is the record-weighted mean prize in that window. It uses past and current observations only.</p><p>Zero prizes are valid. Missing, invalid, negative, non-finite and future-dated values are excluded. Days without valid observations are not invented as zero. Dotted connectors span dates more than one day apart and are not observations.</p><p>All already-filtered finishing places are included, with no additional top-three restriction. Second-filter results are a subset, not an extra amount to add to the first filter. This is a historical descriptive view, not a forecast or betting ROI.</p><div id="quality"></div></div>
<div class="footer">Latest-match age and recent counts use today's date in Japan. Review sample size and recency alongside prize levels.</div>
<script>
"use strict";
const data=__CRP_DATA__,svg=document.getElementById('chart'),details=document.getElementById('details'),ns='http://www.w3.org/2000/svg',byId=id=>document.getElementById(id),DAY=86400000;
const money=v=>'JPY '+new Intl.NumberFormat(undefined,{maximumFractionDigits:2}).format(v),num=v=>new Intl.NumberFormat().format(v),time=date=>Date.parse(date+'T00:00:00Z');
const dates=Array.from(new Set(data.series.flatMap(s=>s.points.map(p=>p.date)))).sort();
const times=dates.map(time);data.series.forEach(s=>s.lookup=new Map(s.points.map(p=>[p.date,p])));
const focus=data.series[data.series.length-1],stats=focus.stats;
byId('focusLabel').textContent=focus.name;byId('prize').textContent=money(stats.total);byId('count').textContent=num(stats.valid);byId('recent').textContent=num(stats.recent_count)+' in the last 28 days';byId('latest').textContent=stats.latest||'No valid match';byId('age').textContent=stats.age===null?'No dated prize data':num(stats.age)+' day(s) ago';
data.series.forEach(s=>{const item=document.createElement('span'),dot=document.createElement('i');dot.className='dot';dot.style.background=s.color;item.append(dot,document.createTextNode(s.name));byId('legend').appendChild(item);const p=document.createElement('p');p.textContent=s.name+': '+num(s.stats.valid)+' valid / '+num(s.stats.records)+' matching; excluded '+num(s.stats.missing)+' missing prize, '+num(s.stats.invalid)+' invalid prize, '+num(s.stats.bad_date)+' invalid date, '+num(s.stats.future)+' future-dated.';byId('quality').appendChild(p)});
let mode='total',active=dates.length-1,pinned=false,geometry=null,cross=null,dots=[],down=null,resizeTimer=null;
function el(tag,attrs,text,parent=svg){const node=document.createElementNS(ns,tag);Object.entries(attrs).forEach(([k,v])=>node.setAttribute(k,String(v)));if(text!==undefined)node.textContent=text;parent.appendChild(node);return node}
function text(parent,tag,value,cls){const node=document.createElement(tag);if(cls)node.className=cls;node.textContent=value;parent.appendChild(node);return node}
function row(parent,key,value){const r=document.createElement('div');r.className='detail-row';text(r,'span',key);text(r,'span',value);parent.appendChild(r)}
function valuesAt(date){return data.series.map(s=>({series:s,point:s.lookup.get(date)}))}
function show(index){active=Math.max(0,Math.min(dates.length-1,index));if(!geometry)return;const date=dates[active],x=geometry.x(times[active]);cross.setAttribute('x1',x);cross.setAttribute('x2',x);dots.forEach(dot=>dot.remove());dots=[];valuesAt(date).forEach(({series,point})=>{if(point)dots.push(el('circle',{cx:x,cy:geometry.y(point[mode]),r:5,fill:series.color,stroke:'#edf3ff','stroke-width':2,'pointer-events':'none'}))});details.replaceChildren();text(details,'div',date+' · '+(mode==='total'?'Daily prize totals':'Mean prize per valid checklist'),'detail-title');const grid=document.createElement('div');grid.className='detail-grid';valuesAt(date).forEach(({series,point})=>{const panel=document.createElement('div');panel.className='scope';const title=text(panel,'div',series.name,'scope-name');title.style.color=series.color;if(!point){text(panel,'div','No valid observation on this date.','muted')}else{row(panel,'Daily total',money(point.total));row(panel,'Valid checklists',num(point.count));row(panel,'Mean / checklist',money(point.mean));row(panel,'28-day trend',money(point[mode==='total'?'rolling_total':'rolling_mean']));row(panel,'Trend sample',num(point.window_count)+' checklists / '+num(point.window_days)+' observed days')}grid.appendChild(panel)});details.appendChild(grid)}
function draw(){svg.replaceChildren();dots=[];const width=Math.max(280,svg.clientWidth||720),height=svg.clientHeight||350,left=64,right=15,top=26,bottom=43,w=width-left-right,h=height-top-bottom;let min=times[0],max=times[times.length-1];if(min===max){min-=DAY;max+=DAY}let largest=1;data.series.forEach(s=>s.points.forEach(p=>{largest=Math.max(largest,p[mode],p[mode==='total'?'rolling_total':'rolling_mean'])}));largest*=1.12;const x=t=>left+(t-min)/(max-min)*w,y=v=>top+h-v/largest*h;geometry={x,y,left,right:width-right,width,min,max};svg.setAttribute('viewBox','0 0 '+width+' '+height);
for(let i=0;i<=4;i++){const value=largest*i/4,yy=y(value);el('line',{x1:left,x2:width-right,y1:yy,y2:yy,stroke:'#2a3a52','stroke-width':1});el('text',{x:left-8,y:yy+4,'text-anchor':'end',fill:'#a5b5cd','font-size':10},new Intl.NumberFormat(undefined,{notation:'compact',maximumFractionDigits:1}).format(value))}el('text',{x:left,y:15,fill:'#a5b5cd','font-size':10},'JPY');
let ticks=dates.length===1?[times[0]]:[0,1,2,3,4].map(i=>min+(max-min)*i/4),labels=new Set();ticks.forEach(t=>{const label=new Intl.DateTimeFormat(undefined,{month:'short',day:'numeric',year:'2-digit',timeZone:'UTC'}).format(new Date(t));if(labels.has(label))return;labels.add(label);el('text',{x:x(t),y:height-14,'text-anchor':t===min?'start':t===max?'end':'middle',fill:'#a5b5cd','font-size':10},label)});
data.series.forEach(s=>{const trend=s.points.map((p,i)=>(i?'L':'M')+x(time(p.date))+','+y(p[mode==='total'?'rolling_total':'rolling_mean'])).join(' ');el('path',{d:trend,fill:'none',stroke:s.color,'stroke-width':2,'stroke-dasharray':'7 5',opacity:.55});for(let i=1;i<s.points.length;i++){const a=s.points[i-1],b=s.points[i];el('line',{x1:x(time(a.date)),y1:y(a[mode]),x2:x(time(b.date)),y2:y(b[mode]),stroke:s.color,'stroke-width':2.2,'stroke-dasharray':time(b.date)-time(a.date)>DAY?'2 5':'none',opacity:.95})}if(s.points.length===1){const p=s.points[0];el('circle',{cx:x(time(p.date)),cy:y(p[mode]),r:4,fill:s.color})}});
cross=el('line',{x1:left,x2:left,y1:top,y2:top+h,stroke:'#d6e3ff','stroke-dasharray':'3 4','stroke-width':1,'pointer-events':'none'});el('rect',{x:left,y:top,width:w,height:h,fill:'transparent','pointer-events':'all'});byId('metricLabel').textContent=mode==='total'?'JPY per observed race day':'JPY per valid checklist';show(active)}
function nearest(clientX){const rect=svg.getBoundingClientRect(),position=(clientX-rect.left)*geometry.width/rect.width,t=geometry.min+(Math.max(geometry.left,Math.min(geometry.right,position))-geometry.left)/(geometry.right-geometry.left)*(geometry.max-geometry.min);let lo=0,hi=times.length-1;while(lo<hi){const mid=Math.floor((lo+hi)/2);if(times[mid]<t)lo=mid+1;else hi=mid}return lo>0&&Math.abs(times[lo-1]-t)<Math.abs(times[lo]-t)?lo-1:lo}
svg.addEventListener('pointermove',e=>{if(e.pointerType==='mouse'&&!pinned)show(nearest(e.clientX))});svg.addEventListener('pointerdown',e=>{down={x:e.clientX,y:e.clientY}});svg.addEventListener('pointerup',e=>{if(down&&Math.abs(e.clientX-down.x)<12&&Math.abs(e.clientY-down.y)<12){pinned=true;show(nearest(e.clientX))}down=null});svg.addEventListener('pointercancel',()=>down=null);svg.addEventListener('pointerleave',()=>{if(!pinned)show(dates.length-1)});svg.addEventListener('keydown',e=>{if(e.key==='ArrowLeft'||e.key==='ArrowRight'){e.preventDefault();pinned=true;show(active+(e.key==='ArrowLeft'?-1:1))}if(e.key==='Escape'){pinned=false;show(dates.length-1)}});
function setMode(next){mode=next;byId('totalMode').setAttribute('aria-pressed',String(mode==='total'));byId('meanMode').setAttribute('aria-pressed',String(mode==='mean'));draw()}byId('totalMode').addEventListener('click',()=>setMode('total'));byId('meanMode').addEventListener('click',()=>setMode('mean'));byId('about').addEventListener('click',()=>{const panel=byId('method');panel.hidden=!panel.hidden;byId('about').setAttribute('aria-expanded',String(!panel.hidden))});window.addEventListener('resize',()=>{clearTimeout(resizeTimer);resizeTimer=setTimeout(draw,100)});draw();
</script></body></html>"""

# NOTES_FEATURE_V1
_NT_FORMAT = "horse-checklist-notes"
_NT_VERSION = 1
_NT_TYPES = ("choice", "text")
_NT_MAX_IMPORT_BYTES = 2_000_000
_NT_MAX_NOTES = 50
_NT_MAX_QUESTIONS_PER_NOTE = 100
_NT_MAX_RESPONSES = 500


def _nt_owner():
    owner = st.session_state.get("user_id")
    if not st.session_state.get("logged_in") or owner is None:
        raise PermissionError("Sign in to use notes.")
    return owner


def _nt_schema(conn):
    conn.execute(
        "CREATE TABLE IF NOT EXISTS note_questions ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, owner_id INTEGER NOT NULL, "
        "question_text TEXT NOT NULL COLLATE NOCASE, "
        "question_type TEXT NOT NULL CHECK(question_type IN ('choice','text')), "
        "options_json TEXT NOT NULL DEFAULT '[]', "
        "created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, "
        "updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, "
        "UNIQUE(owner_id, question_text))"
    )
    conn.execute(
        "CREATE TABLE IF NOT EXISTS notes ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, owner_id INTEGER NOT NULL, "
        "title TEXT NOT NULL COLLATE NOCASE, description TEXT NOT NULL DEFAULT '', "
        "created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, "
        "updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, "
        "UNIQUE(owner_id, title))"
    )
    conn.execute(
        "CREATE TABLE IF NOT EXISTS note_items ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, note_id INTEGER NOT NULL, "
        "question_id INTEGER NOT NULL, position INTEGER NOT NULL, "
        "UNIQUE(note_id, question_id))"
    )
    conn.execute(
        "CREATE TABLE IF NOT EXISTS note_responses ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, owner_id INTEGER NOT NULL, "
        "note_id INTEGER, note_title TEXT NOT NULL, "
        "horse_name TEXT NOT NULL DEFAULT '', race_label TEXT NOT NULL DEFAULT '', "
        "race_date TEXT, status TEXT NOT NULL CHECK(status IN ('draft','complete')), "
        "answers_json TEXT NOT NULL, "
        "created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, "
        "updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)"
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_note_responses_owner "
        "ON note_responses(owner_id, updated_at DESC)"
    )


def _nt_text(value, label, limit, *, required=True, multiline=False):
    text = "" if value is None else str(value).replace("\x00", "")
    text = "".join(ch for ch in text if ch in "\n\t" or (ch >= " " and ch != "\x7f"))
    if multiline:
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        text = "\n".join(line.rstrip() for line in text.split("\n")).strip()
    else:
        text = " ".join(text.split())
    if required and not text:
        raise ValueError(f"Enter {label}.")
    if len(text) > limit:
        raise ValueError(f"{label[:1].upper() + label[1:]} must be at most {limit} characters.")
    return text


def _nt_plain(value):
    text = "" if value is None else str(value)
    escaped = []
    for char in text:
        if char in "\\`*_{}[]()<>#+!|~$:&":
            escaped.append("\\" + char)
        else:
            escaped.append(char)
    return "".join(escaped).replace("\n", "  \n")


def _nt_options(values):
    cleaned, seen = [], set()
    for raw in values:
        if raw is not None and not isinstance(raw, str):
            raise ValueError("Alternatives must be text.")
        text = _nt_text(raw, "an alternative", 120, required=False)
        if not text:
            continue
        if text.casefold() in seen:
            raise ValueError("Alternatives must be unique.")
        seen.add(text.casefold())
        cleaned.append(text)
    if not 2 <= len(cleaned) <= 20:
        raise ValueError("Enter 2 to 20 alternatives for an alternatives question.")
    return cleaned


def _nt_question(text, question_type, options):
    text = _nt_text(text, "a question", 300)
    if question_type not in _NT_TYPES:
        raise ValueError("Choose a question type.")
    return text, question_type, (_nt_options(options) if question_type == "choice" else [])


def _nt_json_list(value):
    import json
    try:
        parsed = json.loads(value or "[]")
    except (TypeError, ValueError):
        return []
    return parsed if isinstance(parsed, list) else []


def _nt_load_questions(conn, owner):
    rows = conn.execute(
        "SELECT q.id, q.question_text, q.question_type, q.options_json, "
        "(SELECT COUNT(*) FROM note_items i JOIN notes n ON n.id=i.note_id "
        "WHERE i.question_id=q.id AND n.owner_id=q.owner_id) AS uses "
        "FROM note_questions q WHERE q.owner_id=? "
        "ORDER BY q.question_text COLLATE NOCASE, q.id",
        (owner,),
    ).fetchall()
    return [
        {"id": r["id"], "text": r["question_text"], "type": r["question_type"],
         "options": [str(v) for v in _nt_json_list(r["options_json"])], "uses": r["uses"]}
        for r in rows
    ]


def _nt_load_notes(conn, owner):
    return [dict(r) for r in conn.execute(
        "SELECT n.id, n.title, n.description, "
        "(SELECT COUNT(*) FROM note_items i WHERE i.note_id=n.id) AS question_count "
        "FROM notes n WHERE n.owner_id=? ORDER BY n.title COLLATE NOCASE, n.id",
        (owner,),
    ).fetchall()]


def _nt_note_questions(conn, owner, note_id):
    rows = conn.execute(
        "SELECT q.id, q.question_text, q.question_type, q.options_json "
        "FROM note_items i JOIN notes n ON n.id=i.note_id AND n.owner_id=? "
        "JOIN note_questions q ON q.id=i.question_id AND q.owner_id=n.owner_id "
        "WHERE i.note_id=? ORDER BY i.position, i.id",
        (owner, note_id),
    ).fetchall()
    return [
        {"id": r["id"], "text": r["question_text"], "type": r["question_type"],
         "options": [str(v) for v in _nt_json_list(r["options_json"])]}
        for r in rows
    ]


def _nt_save_question(text, question_type, options, question_id=None):
    import json
    from contextlib import closing
    owner = _nt_owner()
    text, question_type, options = _nt_question(text, question_type, options)
    with closing(get_db_connection()) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        _nt_schema(conn)
        if question_id is not None and conn.execute(
            "SELECT 1 FROM note_questions WHERE id=? AND owner_id=?", (question_id, owner)
        ).fetchone() is None:
            raise ValueError("This question is no longer available.")
        duplicate = conn.execute(
            "SELECT id FROM note_questions WHERE owner_id=? AND question_text=?", (owner, text)
        ).fetchone()
        if duplicate and duplicate["id"] != question_id:
            raise ValueError("This question already exists.")
        encoded = json.dumps(options, ensure_ascii=False)
        if question_id is None:
            return conn.execute(
                "INSERT INTO note_questions (owner_id, question_text, question_type, options_json) "
                "VALUES (?, ?, ?, ?)", (owner, text, question_type, encoded),
            ).lastrowid
        conn.execute(
            "UPDATE note_questions SET question_text=?, question_type=?, options_json=?, "
            "updated_at=CURRENT_TIMESTAMP WHERE id=? AND owner_id=?",
            (text, question_type, encoded, question_id, owner),
        )
        return question_id


def _nt_delete_question(question_id):
    from contextlib import closing
    owner = _nt_owner()
    with closing(get_db_connection()) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        _nt_schema(conn)
        if conn.execute(
            "SELECT 1 FROM note_items i JOIN notes n ON n.id=i.note_id "
            "WHERE i.question_id=? AND n.owner_id=?", (question_id, owner),
        ).fetchone():
            raise ValueError("Remove this question from its notes before deleting it.")
        if conn.execute(
            "DELETE FROM note_questions WHERE id=? AND owner_id=?", (question_id, owner)
        ).rowcount != 1:
            raise ValueError("This question is no longer available.")


def _nt_merge_order(current_ids, selected_ids):
    selected = list(dict.fromkeys(selected_ids))
    kept = [item for item in current_ids if item in selected]
    return kept + [item for item in selected if item not in kept]


def _nt_save_note(title, description, question_ids, note_id=None):
    from contextlib import closing
    owner = _nt_owner()
    title = _nt_text(title, "a note title", 120)
    description = _nt_text(description, "a description", 1000, required=False, multiline=True)
    ordered = list(dict.fromkeys(question_ids))
    if not 1 <= len(ordered) <= _NT_MAX_QUESTIONS_PER_NOTE:
        raise ValueError(f"Choose 1 to {_NT_MAX_QUESTIONS_PER_NOTE} questions.")
    with closing(get_db_connection()) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        _nt_schema(conn)
        marks = ",".join("?" for _ in ordered)
        found = conn.execute(
            f"SELECT COUNT(*) FROM note_questions WHERE owner_id=? AND id IN ({marks})",
            (owner, *ordered),
        ).fetchone()[0]
        if found != len(ordered):
            raise ValueError("A selected question is no longer available.")
        if note_id is not None and conn.execute(
            "SELECT 1 FROM notes WHERE id=? AND owner_id=?", (note_id, owner)
        ).fetchone() is None:
            raise ValueError("This note is no longer available.")
        duplicate = conn.execute(
            "SELECT id FROM notes WHERE owner_id=? AND title=?", (owner, title)
        ).fetchone()
        if duplicate and duplicate["id"] != note_id:
            raise ValueError("A note with this title already exists.")
        if note_id is None:
            note_id = conn.execute(
                "INSERT INTO notes (owner_id, title, description) VALUES (?, ?, ?)",
                (owner, title, description),
            ).lastrowid
        else:
            conn.execute(
                "UPDATE notes SET title=?, description=?, updated_at=CURRENT_TIMESTAMP "
                "WHERE id=? AND owner_id=?", (title, description, note_id, owner),
            )
            conn.execute("DELETE FROM note_items WHERE note_id=?", (note_id,))
        conn.executemany(
            "INSERT INTO note_items (note_id, question_id, position) VALUES (?, ?, ?)",
            [(note_id, question_id, index) for index, question_id in enumerate(ordered, 1)],
        )
        return note_id


def _nt_move_question(note_id, question_id, delta):
    from contextlib import closing
    owner = _nt_owner()
    with closing(get_db_connection()) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        _nt_schema(conn)
        ids = [q["id"] for q in _nt_note_questions(conn, owner, note_id)]
        if question_id not in ids:
            raise ValueError("This note question is no longer available.")
        index = ids.index(question_id)
        target = index + delta
        if 0 <= target < len(ids):
            ids[index], ids[target] = ids[target], ids[index]
            for position, item in enumerate(ids, 1):
                conn.execute(
                    "UPDATE note_items SET position=? WHERE note_id=? AND question_id=?",
                    (position, note_id, item),
                )


def _nt_delete_note(note_id):
    from contextlib import closing
    owner = _nt_owner()
    with closing(get_db_connection()) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        _nt_schema(conn)
        if conn.execute("SELECT 1 FROM notes WHERE id=? AND owner_id=?", (note_id, owner)).fetchone() is None:
            raise ValueError("This note is no longer available.")
        conn.execute("DELETE FROM note_items WHERE note_id=?", (note_id,))
        conn.execute("UPDATE note_responses SET note_id=NULL WHERE note_id=? AND owner_id=?", (note_id, owner))
        conn.execute("DELETE FROM notes WHERE id=? AND owner_id=?", (note_id, owner))


def _nt_answer_value(question, raw):
    if question["type"] == "choice":
        return raw if raw in question["options"] else None
    text = _nt_text(raw, "an answer", 2000, required=False, multiline=True)
    return text or None


def _nt_save_response(note_id, horse_name, race_label, race_date, answers, *, response_id=None, require_complete=False):
    import json
    from contextlib import closing
    from datetime import date
    owner = _nt_owner()
    horse_name = _nt_text(horse_name, "a horse name", 120, required=False)
    race_label = _nt_text(race_label, "a race label", 200, required=False)
    if race_date is not None and not isinstance(race_date, date):
        raise ValueError("Enter a valid race date.")
    with closing(get_db_connection()) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        _nt_schema(conn)
        note = conn.execute("SELECT id, title FROM notes WHERE id=? AND owner_id=?", (note_id, owner)).fetchone()
        if note is None:
            raise ValueError("This note is no longer available.")
        if response_id is not None and conn.execute(
            "SELECT 1 FROM note_responses WHERE id=? AND owner_id=?", (response_id, owner)
        ).fetchone() is None:
            raise ValueError("This saved response is no longer available.")
        questions = _nt_note_questions(conn, owner, note_id)
        if not questions:
            raise ValueError("This note has no questions.")
        snapshot = []
        for question in questions:
            snapshot.append({
                "question_id": question["id"], "question": question["text"], "type": question["type"],
                "options": question["options"], "answer": _nt_answer_value(question, answers.get(question["id"])),
            })
        complete = all(item["answer"] for item in snapshot)
        if require_complete and not complete:
            raise ValueError("Answer every question before saving as complete.")
        values = (
            note["title"], horse_name, race_label, race_date.isoformat() if race_date else None,
            "complete" if complete else "draft", json.dumps(snapshot, ensure_ascii=False),
        )
        if response_id is None:
            return conn.execute(
                "INSERT INTO note_responses (owner_id, note_id, note_title, horse_name, race_label, "
                "race_date, status, answers_json) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (owner, note_id, *values),
            ).lastrowid
        conn.execute(
            "UPDATE note_responses SET note_id=?, note_title=?, horse_name=?, race_label=?, race_date=?, "
            "status=?, answers_json=?, updated_at=CURRENT_TIMESTAMP WHERE id=? AND owner_id=?",
            (note_id, *values, response_id, owner),
        )
        return response_id


def _nt_delete_response(response_id):
    from contextlib import closing
    owner = _nt_owner()
    with closing(get_db_connection()) as conn, conn:
        _nt_schema(conn)
        if conn.execute(
            "DELETE FROM note_responses WHERE id=? AND owner_id=?", (response_id, owner)
        ).rowcount != 1:
            raise ValueError("This saved response is no longer available.")


def _nt_export(note_ids, include_responses=False):
    import json
    from contextlib import closing
    from datetime import datetime
    owner = _nt_owner()
    ids = list(dict.fromkeys(note_ids))
    if not ids:
        raise ValueError("Choose at least one note to export.")
    with closing(get_db_connection()) as conn:
        _nt_schema(conn)
        marks = ",".join("?" for _ in ids)
        notes = conn.execute(
            f"SELECT id, title, description FROM notes WHERE owner_id=? AND id IN ({marks}) "
            "ORDER BY title COLLATE NOCASE, id", (owner, *ids),
        ).fetchall()
        if len(notes) != len(ids):
            raise ValueError("A selected note is no longer available.")
        payload = {
            "format": _NT_FORMAT, "version": _NT_VERSION,
            "exported_at": datetime.now().isoformat(timespec="seconds"), "notes": [],
        }
        for note in notes:
            payload["notes"].append({
                "title": note["title"], "description": note["description"],
                "questions": [
                    {"text": q["text"], "type": q["type"], "options": q["options"]}
                    for q in _nt_note_questions(conn, owner, note["id"])
                ],
            })
        if include_responses:
            responses = conn.execute(
                f"SELECT note_title, horse_name, race_label, race_date, status, answers_json "
                f"FROM note_responses WHERE owner_id=? AND note_id IN ({marks}) ORDER BY id",
                (owner, *ids),
            ).fetchall()
            payload["responses"] = [
                {"note": r["note_title"], "horse": r["horse_name"], "race": r["race_label"],
                 "race_date": r["race_date"], "status": r["status"],
                 "answers": [
                     {"question": a.get("question"), "type": a.get("type"),
                      "options": a.get("options") or [], "answer": a.get("answer")}
                     for a in _nt_json_list(r["answers_json"]) if isinstance(a, dict)
                 ]}
                for r in responses
            ]
    return json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")


def _nt_parse_import(data, include_responses=False):
    import json
    from datetime import date
    if len(data) > _NT_MAX_IMPORT_BYTES:
        raise ValueError("The import file is larger than 2 MB.")
    try:
        payload = json.loads(data.decode("utf-8-sig"))
    except (UnicodeDecodeError, ValueError) as error:
        raise ValueError("The file must be valid UTF-8 JSON.") from error
    if not isinstance(payload, dict) or payload.get("format") != _NT_FORMAT:
        raise ValueError("This file is not a horse checklist notes export.")
    if payload.get("version") != _NT_VERSION:
        raise ValueError("Unsupported notes export version.")
    raw_notes = payload.get("notes")
    if not isinstance(raw_notes, list) or not 1 <= len(raw_notes) <= _NT_MAX_NOTES:
        raise ValueError(f"The file must contain 1 to {_NT_MAX_NOTES} notes.")
    notes, titles = [], set()
    for number, raw in enumerate(raw_notes, 1):
        if not isinstance(raw, dict):
            raise ValueError(f"Note {number} is invalid.")
        try:
            title = _nt_text(raw.get("title"), "a note title", 120)
            description = _nt_text(raw.get("description"), "a description", 1000, required=False, multiline=True)
            raw_questions = raw.get("questions")
            if not isinstance(raw_questions, list) or not 1 <= len(raw_questions) <= _NT_MAX_QUESTIONS_PER_NOTE:
                raise ValueError(f"A note must contain 1 to {_NT_MAX_QUESTIONS_PER_NOTE} questions.")
            questions, seen = [], set()
            for item in raw_questions:
                if not isinstance(item, dict):
                    raise ValueError("A question is invalid.")
                options = item.get("options", [])
                if not isinstance(options, list):
                    raise ValueError("Question alternatives must be a list.")
                text, question_type, options = _nt_question(item.get("text"), item.get("type"), options)
                if text.casefold() in seen:
                    raise ValueError("A note repeats a question.")
                seen.add(text.casefold())
                questions.append({"text": text, "type": question_type, "options": options})
        except ValueError as error:
            raise ValueError(f"Note {number}: {error}") from error
        if title.casefold() in titles:
            raise ValueError(f"Note {number}: the file repeats the title {title}.")
        titles.add(title.casefold())
        notes.append({"title": title, "description": description, "questions": questions})
    responses = []
    if include_responses and payload.get("responses") is not None:
        raw_responses = payload["responses"]
        if not isinstance(raw_responses, list) or len(raw_responses) > _NT_MAX_RESPONSES:
            raise ValueError(f"The file may contain at most {_NT_MAX_RESPONSES} responses.")
        for number, raw in enumerate(raw_responses, 1):
            try:
                if not isinstance(raw, dict):
                    raise ValueError("The response is invalid.")
                race_date = raw.get("race_date")
                if race_date not in (None, ""):
                    race_date = date.fromisoformat(str(race_date)).isoformat()
                else:
                    race_date = None
                raw_answers = raw.get("answers")
                if not isinstance(raw_answers, list) or not 1 <= len(raw_answers) <= _NT_MAX_QUESTIONS_PER_NOTE:
                    raise ValueError("The response needs 1 to 100 answers.")
                answers = []
                for item in raw_answers:
                    if not isinstance(item, dict):
                        raise ValueError("An answer is invalid.")
                    options = item.get("options", [])
                    if not isinstance(options, list):
                        raise ValueError("Answer alternatives must be a list.")
                    text, question_type, options = _nt_question(item.get("question"), item.get("type"), options)
                    answer = item.get("answer")
                    if answer is not None and not isinstance(answer, str):
                        raise ValueError("Answers must be text.")
                    answer = _nt_text(answer, "an answer", 2000, required=False, multiline=True) or None
                    if answer and question_type == "choice" and answer not in options:
                        raise ValueError("A choice answer is not one of its alternatives.")
                    answers.append({"question_id": None, "question": text, "type": question_type, "options": options, "answer": answer})
                responses.append({
                    "note": _nt_text(raw.get("note"), "a response note title", 120),
                    "horse": _nt_text(raw.get("horse"), "a horse name", 120, required=False),
                    "race": _nt_text(raw.get("race"), "a race label", 200, required=False),
                    "race_date": race_date, "answers": answers,
                })
            except ValueError as error:
                raise ValueError(f"Response {number}: {error}") from error
    return {"notes": notes, "responses": responses}


def _nt_unique_name(conn, table, column, owner, base, limit):
    sql = f'SELECT 1 FROM "{table}" WHERE owner_id=? AND "{column}"=?'
    if conn.execute(sql, (owner, base)).fetchone() is None:
        return base
    for number in range(1, 1000):
        suffix = " (imported)" if number == 1 else f" (imported {number})"
        candidate = base[:limit - len(suffix)].rstrip() + suffix
        if conn.execute(sql, (owner, candidate)).fetchone() is None:
            return candidate
    raise ValueError("Could not choose a unique imported name.")


def _nt_import(data, include_responses=False):
    import json
    from contextlib import closing
    parsed = _nt_parse_import(data, include_responses)
    owner = _nt_owner()
    summary = {"notes": 0, "created_questions": 0, "reused_questions": 0, "responses": 0}
    with closing(get_db_connection()) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        _nt_schema(conn)
        question_cache, note_ids = {}, {}
        for note in parsed["notes"]:
            ordered = []
            for question in note["questions"]:
                signature = (question["text"].casefold(), question["type"], tuple(v.casefold() for v in question["options"]))
                if signature not in question_cache:
                    existing = conn.execute(
                        "SELECT id, question_type, options_json FROM note_questions WHERE owner_id=? AND question_text=?",
                        (owner, question["text"]),
                    ).fetchone()
                    same = bool(existing and existing["question_type"] == question["type"] and
                                tuple(str(v).casefold() for v in _nt_json_list(existing["options_json"])) == signature[2])
                    if same:
                        question_cache[signature] = existing["id"]
                        summary["reused_questions"] += 1
                    else:
                        text = _nt_unique_name(conn, "note_questions", "question_text", owner, question["text"], 300)
                        question_cache[signature] = conn.execute(
                            "INSERT INTO note_questions (owner_id, question_text, question_type, options_json) VALUES (?, ?, ?, ?)",
                            (owner, text, question["type"], json.dumps(question["options"], ensure_ascii=False)),
                        ).lastrowid
                        summary["created_questions"] += 1
                ordered.append(question_cache[signature])
            title = _nt_unique_name(conn, "notes", "title", owner, note["title"], 120)
            note_id = conn.execute(
                "INSERT INTO notes (owner_id, title, description) VALUES (?, ?, ?)",
                (owner, title, note["description"]),
            ).lastrowid
            conn.executemany(
                "INSERT INTO note_items (note_id, question_id, position) VALUES (?, ?, ?)",
                [(note_id, qid, index) for index, qid in enumerate(ordered, 1)],
            )
            note_ids[note["title"].casefold()] = (note_id, title)
            summary["notes"] += 1
        for response in parsed["responses"]:
            linked = note_ids.get(response["note"].casefold())
            complete = all(item["answer"] for item in response["answers"])
            conn.execute(
                "INSERT INTO note_responses (owner_id, note_id, note_title, horse_name, race_label, race_date, "
                "status, answers_json) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (owner, linked[0] if linked else None, linked[1] if linked else response["note"],
                 response["horse"], response["race"], response["race_date"],
                 "complete" if complete else "draft", json.dumps(response["answers"], ensure_ascii=False)),
            )
            summary["responses"] += 1
    return summary


def _nt_menu_options(options):
    pages = list(options)
    if "Notes" not in pages:
        pages.append("Notes")
    return pages


def _nt_message_keys(owner):
    return f"nt_message_{owner}", f"nt_error_{owner}"


def _nt_flash(owner, text, error=False):
    message_key, error_key = _nt_message_keys(owner)
    st.session_state[error_key if error else message_key] = text


def _nt_set_pending(prefix, value):
    st.session_state[prefix + "pending"] = (value,)


def _nt_apply_pending(prefix, select_key):
    if prefix + "pending" in st.session_state:
        st.session_state[select_key] = st.session_state.pop(prefix + "pending")[0]


def _nt_load_response(owner, response_id):
    from contextlib import closing
    from datetime import date
    import sqlite3
    prefix = f"nt_fill_{owner}_"
    rev = st.session_state.get(prefix + "rev", 0)
    try:
        if _nt_owner() != owner:
            raise PermissionError("Sign in again.")
        with closing(get_db_connection()) as conn:
            _nt_schema(conn)
            response = conn.execute("SELECT * FROM note_responses WHERE id=? AND owner_id=?", (response_id, owner)).fetchone()
            if response is None:
                raise ValueError("This saved response is no longer available.")
            note_id = response["note_id"]
            if note_id is None or conn.execute("SELECT 1 FROM notes WHERE id=? AND owner_id=?", (note_id, owner)).fetchone() is None:
                raise ValueError("The note template was deleted, so this response is view-only.")
            questions = _nt_note_questions(conn, owner, note_id)
        saved = [a for a in _nt_json_list(response["answers_json"]) if isinstance(a, dict)]
        by_id = {a.get("question_id"): a for a in saved if a.get("question_id") is not None}
        by_text = {str(a.get("question", "")).casefold(): a for a in saved}
        st.session_state[prefix + "note"] = note_id
        st.session_state[f"{prefix}{rev}_horse"] = response["horse_name"]
        st.session_state[f"{prefix}{rev}_label"] = response["race_label"]
        try:
            st.session_state[f"{prefix}{rev}_date"] = date.fromisoformat(response["race_date"]) if response["race_date"] else None
        except ValueError:
            st.session_state[f"{prefix}{rev}_date"] = None
        for question in questions:
            saved_answer = by_id.get(question["id"]) or by_text.get(question["text"].casefold()) or {}
            value = saved_answer.get("answer")
            key = f"{prefix}{rev}_a_{note_id}_{question['id']}"
            if question["type"] == "choice":
                st.session_state[key] = value if value in question["options"] else None
            else:
                st.session_state[key] = value or ""
        st.session_state[prefix + "editing"] = (response_id, note_id)
    except (PermissionError, ValueError) as error:
        _nt_flash(owner, str(error), True)
    except sqlite3.Error:
        _nt_flash(owner, "Could not load the saved response.", True)


def _nt_cancel_edit(owner):
    prefix = f"nt_fill_{owner}_"
    st.session_state[prefix + "rev"] = st.session_state.get(prefix + "rev", 0) + 1
    st.session_state.pop(prefix + "editing", None)


def _nt_move_callback(owner, note_id, question_id, delta):
    import sqlite3
    try:
        _nt_move_question(note_id, question_id, delta)
    except ValueError as error:
        _nt_flash(owner, str(error), True)
    except sqlite3.Error:
        _nt_flash(owner, "Could not reorder the note.", True)


# NOTES_FORMS_STYLE_V1
_NTS_CSS = """<style>
.st-key-nts_page [data-testid="stTabs"] button[role="tab"]{min-height:3rem;font-weight:600;}
.st-key-nts_page [data-testid="stTabs"] button[aria-selected="true"]{color:#00a38d;}
.st-key-nts_page [data-baseweb="tab-highlight"]{background-color:#00a38d;}
.st-key-nts_page [data-testid="stForm"]{border:1px solid rgba(128,128,128,.35);border-top:6px solid #008272;border-radius:10px;padding:1.1rem;}
.st-key-nts_page [class*="st-key-nts_card_"]{border:1px solid rgba(128,128,128,.35);border-left:6px solid #008272;border-radius:10px;padding:1rem 1.1rem;margin-bottom:.8rem;background:var(--secondary-background-color);}
.st-key-nts_page [data-testid="stRadio"] [role="radiogroup"]{gap:.45rem;}
.st-key-nts_page [data-testid="stRadio"] label[data-baseweb="radio"]{border:1px solid rgba(128,128,128,.4);border-radius:8px;padding:.7rem .9rem;min-height:3rem;width:100%;margin:0;align-items:center;}
.st-key-nts_page [data-testid="stRadio"] label[data-baseweb="radio"]:hover{background:rgba(0,130,114,.14);}
.st-key-nts_page [data-testid="stRadio"] label[data-baseweb="radio"]:has(input:checked){border-color:#008272;background:rgba(0,130,114,.22);}
.st-key-nts_page button[kind="primary"]{background-color:#008272;border-color:#008272;color:#fff;border-radius:8px;min-height:3rem;}
.st-key-nts_page button[kind="primary"]:hover{background-color:#006b5e;border-color:#006b5e;}
.st-key-nts_page button[kind="secondary"]{border-radius:8px;min-height:3rem;}
.st-key-nts_page [data-testid="stTextInput"] input,.st-key-nts_page [data-testid="stTextArea"] textarea{border-radius:6px;}
.st-key-nts_page [class*="st-key-nts_alt_"] [data-testid="stHorizontalBlock"]{flex-wrap:nowrap !important;align-items:center;gap:.5rem;}
.st-key-nts_page [class*="st-key-nts_alt_"] [data-testid="stColumn"]{min-width:0 !important;}
.nts-dot{width:1.15rem;height:1.15rem;border:2px solid rgba(128,128,128,.8);border-radius:50%;margin:auto;}
.nts-header{border:1px solid rgba(128,128,128,.35);border-top:8px solid #008272;border-radius:10px;padding:1.2rem 1.3rem;margin:.25rem 0 1rem;background:var(--secondary-background-color);}
.nts-header h2{margin:0 0 .35rem;padding:0;font-size:1.6rem;}
.nts-header p{margin:.25rem 0 0;opacity:.8;}
</style>"""


def _nts_add_option(prefix, maximum):
    key = prefix + "_count"
    count = int(st.session_state.get(key, 4))
    if count < maximum:
        st.session_state[key] = count + 1


def _nts_remove_option(prefix, index, minimum):
    key = prefix + "_count"
    count = int(st.session_state.get(key, minimum))
    if count <= minimum or not 0 <= index < count:
        return
    for position in range(index, count - 1):
        st.session_state[f"{prefix}_opt_{position}"] = st.session_state.get(f"{prefix}_opt_{position + 1}", "")
    st.session_state.pop(f"{prefix}_opt_{count - 1}", None)
    st.session_state[key] = count - 1


def _nts_alternatives_editor(prefix, kind, initial=None, default_count=4, minimum=2, maximum=20):
    count_key = prefix + "_count"
    if count_key not in st.session_state:
        values = [str(value) for value in (initial or [])]
        start = len(values) if values else default_count
        start = min(maximum, max(minimum, start))
        st.session_state[count_key] = start
        for index in range(start):
            st.session_state[f"{prefix}_opt_{index}"] = values[index] if index < len(values) else ""
    count = min(maximum, max(minimum, int(st.session_state[count_key])))
    st.session_state[count_key] = count
    values = []
    with st.container(key=f"nts_alt_{kind}"):
        for index in range(count):
            dot_column, field_column, remove_column = st.columns([1, 9, 2], vertical_alignment="center")
            with dot_column:
                st.markdown('<div class="nts-dot"></div>', unsafe_allow_html=True)
            with field_column:
                values.append(st.text_input(
                    f"Option {index + 1}", key=f"{prefix}_opt_{index}", max_chars=120,
                    placeholder=f"Option {index + 1}", label_visibility="collapsed",
                ))
            with remove_column:
                st.button("✕", key=f"{prefix}_remove_{index}", disabled=count <= minimum,
                          help="Remove option", on_click=_nts_remove_option, args=(prefix, index, minimum))
        st.button("＋ Add option", key=prefix + "_add", disabled=count >= maximum,
                  on_click=_nts_add_option, args=(prefix, maximum))
        st.caption(f"{count} of {maximum} options")
    return values


def _nts_header_card(title, description, question_count):
    import html
    body = f"<h2>{html.escape(str(title))}</h2>"
    if description:
        body += "<p>" + html.escape(str(description)).replace("\r", "").replace("\n", "<br>") + "</p>"
    body += f"<p>{question_count} questions · <span style=\"color:#e5484d\">*</span> Required</p>"
    st.markdown(f'<div class="nts-header">{body}</div>', unsafe_allow_html=True)


def _nts_question_title(number, text):
    st.markdown(f"**{number}. {_nt_plain(text)}** :red[\\*]")


def _nts_type_caption(question_type):
    st.caption("Choose one" if question_type == "choice" else "Written answer")


def _nts_preview(question, key):
    with st.container(key="nts_card_preview"):
        st.caption("Preview")
        _nts_question_title(1, question["text"])
        if question["type"] == "choice":
            st.radio("Preview", question["options"], index=None, disabled=True, key=key,
                     label_visibility="collapsed", format_func=_nt_plain)
        else:
            st.text_area("Preview", disabled=True, placeholder="Enter your answer", key=key,
                         label_visibility="collapsed", height=90)

def _nt_fill_tab(owner):
    from contextlib import closing
    from datetime import date
    import sqlite3
    prefix = f"nt_fill_{owner}_"
    rev = st.session_state.get(prefix + "rev", 0)
    with closing(get_db_connection()) as conn:
        notes = _nt_load_notes(conn, owner)
    if not notes:
        st.info("Create a note template in the Note templates tab first.")
        return
    ids = [note["id"] for note in notes]
    lookup = {note["id"]: note for note in notes}
    select_key = prefix + "note"
    if select_key in st.session_state and st.session_state[select_key] not in ids:
        st.session_state[select_key] = None
    note_id = st.selectbox(
        "Note", ids, index=None, key=select_key, placeholder="Choose a note",
        format_func=lambda item: f"{lookup[item]['title']} ({lookup[item]['question_count']} questions)",
    )
    if note_id is not None:
        with closing(get_db_connection()) as conn:
            questions = _nt_note_questions(conn, owner, note_id)
        editing = st.session_state.get(prefix + "editing")
        editing_id = editing[0] if editing and editing[1] == note_id else None
        _nts_header_card(lookup[note_id]["title"], lookup[note_id]["description"], len(questions))
        if editing_id is not None:
            st.info(f"Editing saved response #{editing_id}. Changes replace its stored answers.")
            st.button("Cancel editing", key=prefix + "cancel", on_click=_nt_cancel_edit, args=(owner,))
        with st.container(key="nts_card_race_details"):
            st.markdown("**Race details (optional)**")
            meta_left, meta_middle, meta_right = st.columns(3)
            with meta_left:
                horse_name = st.text_input("Horse", max_chars=120, key=f"{prefix}{rev}_horse")
            with meta_middle:
                race_label = st.text_input("Race", max_chars=200, key=f"{prefix}{rev}_label")
            with meta_right:
                race_date = st.date_input(
                    "Race date", value=None, min_value=date(1980, 1, 1),
                    max_value=date(2100, 12, 31), key=f"{prefix}{rev}_date",
                )
        answers, answered = {}, 0
        for number, question in enumerate(questions, 1):
            key = f"{prefix}{rev}_a_{note_id}_{question['id']}"
            with st.container(key=f"nts_card_{note_id}_{question['id']}"):
                _nts_question_title(number, question["text"])
                _nts_type_caption(question["type"])
                if question["type"] == "choice":
                    if key in st.session_state and st.session_state[key] not in (None, *question["options"]):
                        st.session_state[key] = None
                    value = st.radio(question["text"], question["options"], index=None, key=key,
                                     format_func=_nt_plain, label_visibility="collapsed")
                else:
                    value = st.text_area(question["text"], key=key, max_chars=2000, height=90,
                                         placeholder="Enter your answer", label_visibility="collapsed")
            answers[question["id"]] = value
            if _nt_answer_value(question, value):
                answered += 1
        total = len(questions)
        st.progress(answered / total if total else 0.0)
        if answered == total and total:
            st.success(f"All {total} questions answered.")
        else:
            st.caption(f"{answered} of {total} answered. Complete notes need every question answered.")
        complete_column, draft_column = st.columns(2)
        pressed = None
        with complete_column:
            if st.button("Save as complete", type="primary", width="stretch", key=prefix + "complete",
                         disabled=not total or answered != total):
                pressed = True
        with draft_column:
            if st.button("Save draft", width="stretch", key=prefix + "draft", disabled=not total):
                pressed = False
        if pressed is not None:
            try:
                _nt_save_response(
                    note_id, horse_name, race_label, race_date, answers,
                    response_id=editing_id, require_complete=pressed,
                )
            except (PermissionError, ValueError) as error:
                st.error(str(error))
            except sqlite3.Error:
                st.error("Could not save the response. No partial changes were committed.")
            else:
                st.session_state[prefix + "rev"] = rev + 1
                st.session_state.pop(prefix + "editing", None)
                _nt_flash(owner, "Note saved." if pressed else "Draft saved.")
                st.rerun()
    st.divider()
    _nt_saved_responses(owner)



def _nt_saved_responses(owner):
    import sqlite3
    from contextlib import closing
    prefix = f"nt_fill_{owner}_"
    st.subheader("Saved responses")
    with closing(get_db_connection()) as conn:
        rows = [dict(r) for r in conn.execute(
            "SELECT * FROM note_responses WHERE owner_id=? ORDER BY updated_at DESC, id DESC LIMIT 100", (owner,),
        ).fetchall()]
    if not rows:
        st.caption("No saved responses yet.")
        return
    lookup = {row["id"]: row for row in rows}
    select_key = prefix + "saved"
    if select_key in st.session_state and st.session_state[select_key] not in lookup:
        st.session_state[select_key] = None
    selected = st.selectbox(
        "Response", list(lookup), index=None, key=select_key, placeholder="Choose a saved response",
        format_func=lambda item: " · ".join(part for part in [
            lookup[item]["race_date"] or lookup[item]["updated_at"][:10], lookup[item]["note_title"],
            lookup[item]["horse_name"], lookup[item]["status"],
        ] if part),
    )
    if selected is None:
        return
    row = lookup[selected]
    st.caption(" · ".join(part for part in [row["horse_name"], row["race_label"], row["race_date"]] if part) or "No race details")
    for item in [a for a in _nt_json_list(row["answers_json"]) if isinstance(a, dict)]:
        st.markdown("**" + _nt_plain(item.get("question")) + "**")
        st.markdown(_nt_plain(item.get("answer")) if item.get("answer") else "_Not answered_")
    edit_column, delete_column = st.columns(2)
    with edit_column:
        st.button("Edit response", key=prefix + "edit", width="stretch",
                  on_click=_nt_load_response, args=(owner, selected))
    with delete_column:
        confirmed = st.checkbox("Confirm deletion", key=f"{prefix}delete_confirm_{selected}")
        if st.button("Delete response", key=f"{prefix}delete_{selected}", disabled=not confirmed):
            try:
                _nt_delete_response(selected)
            except ValueError as error:
                st.error(str(error))
            except sqlite3.Error:
                st.error("Could not delete the response.")
            else:
                _nt_flash(owner, "Saved response deleted.")
                st.rerun()


def _nt_questions_tab(owner):
    import sqlite3
    from contextlib import closing
    prefix = f"nt_questions_{owner}_"
    rev = st.session_state.get(prefix + "rev", 0)
    with closing(get_db_connection()) as conn:
        questions = _nt_load_questions(conn, owner)
    type_labels = {"choice": "Choice (alternatives)", "text": "Text (written answer)"}
    with st.container(key="nts_card_new_question"):
        st.markdown("**New question**")
        text = st.text_input("Question", key=f"{prefix}new_text_{rev}", max_chars=300,
                             placeholder="Enter your question")
        question_type = st.radio("Answer type", list(_NT_TYPES), format_func=type_labels.get,
                                 horizontal=True, key=f"{prefix}new_type_{rev}")
        if question_type == "choice":
            options = _nts_alternatives_editor(f"{prefix}new_{rev}", "new")
        else:
            options = []
            st.caption("Respondents will type a written answer.")
        add_clicked = st.button("Add question", type="primary", width="stretch", key=f"{prefix}add_{rev}")
    if add_clicked:
        try:
            _nt_save_question(text, question_type, options)
        except (PermissionError, ValueError) as error:
            st.error(str(error))
        except sqlite3.Error:
            st.error("Could not save the question.")
        else:
            st.session_state[prefix + "rev"] = rev + 1
            _nt_flash(owner, "Question added.")
            st.rerun()
    if not questions:
        st.info("No questions registered yet.")
        return
    st.dataframe(
        [{"Question": q["text"], "Type": type_labels[q["type"]], "Alternatives": " | ".join(q["options"]),
          "Used in notes": q["uses"]} for q in questions],
        width="stretch", hide_index=True,
    )
    lookup = {q["id"]: q for q in questions}
    select_key = prefix + "edit_select"
    _nt_apply_pending(prefix, select_key)
    if select_key in st.session_state and st.session_state[select_key] not in lookup:
        st.session_state[select_key] = None
    selected = st.selectbox("Edit or delete a question", list(lookup), index=None, key=select_key,
                            format_func=lambda item: lookup[item]["text"], placeholder="Choose a question")
    if selected is None:
        return
    question = lookup[selected]
    _nts_preview(question, f"{prefix}preview_{selected}_{rev}")
    edit_prefix = f"{prefix}edit_{selected}_{rev}"
    with st.container(key="nts_card_edit_question"):
        st.markdown("**Edit question**")
        new_text = st.text_input("Question", value=question["text"], max_chars=300, key=edit_prefix + "_text")
        new_type = st.radio("Answer type", list(_NT_TYPES), index=_NT_TYPES.index(question["type"]),
                            format_func=type_labels.get, horizontal=True, key=edit_prefix + "_type")
        if new_type == "choice":
            new_options = _nts_alternatives_editor(edit_prefix, "edit", initial=question["options"])
        else:
            new_options = []
            st.caption("Respondents will type a written answer.")
        save_clicked = st.button("Save question", type="primary", width="stretch", key=edit_prefix + "_save")
    if save_clicked:
        try:
            _nt_save_question(new_text, new_type, new_options, selected)
        except (PermissionError, ValueError) as error:
            st.error(str(error))
        except sqlite3.Error:
            st.error("Could not save the question.")
        else:
            st.session_state[prefix + "rev"] = rev + 1
            _nt_flash(owner, "Question updated. Saved responses keep their original wording.")
            st.rerun()
    confirmed = st.checkbox("Confirm question deletion", key=f"{prefix}delete_confirm_{selected}")
    if st.button("Delete question", key=f"{prefix}delete_{selected}", disabled=not confirmed):
        try:
            _nt_delete_question(selected)
        except ValueError as error:
            st.error(str(error))
        except sqlite3.Error:
            st.error("Could not delete the question.")
        else:
            _nt_set_pending(prefix, None)
            _nt_flash(owner, "Question deleted.")
            st.rerun()



def _nt_notes_tab(owner):
    import sqlite3
    from contextlib import closing
    prefix = f"nt_notes_{owner}_"
    rev = st.session_state.get(prefix + "rev", 0)
    with closing(get_db_connection()) as conn:
        questions = _nt_load_questions(conn, owner)
        notes = _nt_load_notes(conn, owner)
    if not questions:
        st.info("Add questions in the Questions tab first.")
        return
    note_lookup = {note["id"]: note for note in notes}
    select_key = prefix + "select"
    _nt_apply_pending(prefix, select_key)
    if select_key in st.session_state and st.session_state[select_key] not in note_lookup:
        st.session_state[select_key] = None
    selected = st.selectbox("Note template", list(note_lookup), index=None, key=select_key,
                            placeholder="Create a new note",
                            format_func=lambda item: note_lookup[item]["title"])
    current = []
    existing = {"title": "", "description": ""}
    if selected is not None:
        with closing(get_db_connection()) as conn:
            current = [q["id"] for q in _nt_note_questions(conn, owner, selected)]
        existing = note_lookup[selected]
    question_lookup = {q["id"]: q for q in questions}
    token = f"{rev}_{selected}"
    with st.form(f"{prefix}form_{token}"):
        title = st.text_input("Title", value=existing["title"], max_chars=120)
        description = st.text_area("Description (optional)", value=existing["description"], max_chars=1000, height=90)
        chosen = st.multiselect("Questions", list(question_lookup), default=current,
                                format_func=lambda item: question_lookup[item]["text"])
        submitted = st.form_submit_button("Save note", type="primary")
    if submitted:
        try:
            ordered = _nt_merge_order(current, chosen)
            saved_id = _nt_save_note(title, description, ordered, selected)
        except (PermissionError, ValueError) as error:
            st.error(str(error))
        except sqlite3.Error:
            st.error("Could not save the note.")
        else:
            st.session_state[prefix + "rev"] = rev + 1
            _nt_set_pending(prefix, saved_id)
            _nt_flash(owner, "Note saved. Use the arrows to change question order.")
            st.rerun()
    if selected is None:
        return
    st.markdown("**Question order**")
    for position, question_id in enumerate(current):
        text_column, up_column, down_column = st.columns([8, 1, 1])
        text_column.markdown(f"{position + 1}. " + _nt_plain(question_lookup[question_id]["text"]))
        up_column.button("↑", key=f"{prefix}up_{selected}_{question_id}", disabled=position == 0,
                         on_click=_nt_move_callback, args=(owner, selected, question_id, -1))
        down_column.button("↓", key=f"{prefix}down_{selected}_{question_id}", disabled=position == len(current) - 1,
                           on_click=_nt_move_callback, args=(owner, selected, question_id, 1))
    confirmed = st.checkbox("Confirm note deletion", key=f"{prefix}delete_confirm_{selected}",
                            help="Deletes the template only. Saved responses and registered questions are kept.")
    if st.button("Delete note", key=f"{prefix}delete_{selected}", disabled=not confirmed):
        try:
            _nt_delete_note(selected)
        except ValueError as error:
            st.error(str(error))
        except sqlite3.Error:
            st.error("Could not delete the note.")
        else:
            _nt_set_pending(prefix, None)
            st.session_state[prefix + "rev"] = rev + 1
            _nt_flash(owner, "Note deleted. Saved responses were kept.")
            st.rerun()


def _nt_share_tab(owner):
    import sqlite3
    from contextlib import closing
    from datetime import datetime
    prefix = f"nt_share_{owner}_"
    rev = st.session_state.get(prefix + "rev", 0)
    with closing(get_db_connection()) as conn:
        notes = _nt_load_notes(conn, owner)
    st.markdown("**Export**")
    if notes:
        lookup = {note["id"]: note for note in notes}
        selected = st.multiselect("Notes to export", list(lookup), default=list(lookup),
                                  format_func=lambda item: lookup[item]["title"], key=prefix + "export_notes")
        include = st.checkbox("Include my saved answers", value=False, key=prefix + "include_answers",
                              help="Answers can contain private betting notes, horse names, and race details.")
        try:
            data = _nt_export(selected, include) if selected else None
        except (PermissionError, ValueError) as error:
            st.error(str(error))
            data = None
        st.download_button("Export notes (JSON)", data=data or b"", disabled=data is None,
                           file_name="horse_notes_" + datetime.now().strftime("%Y%m%d_%H%M%S") + ".json",
                           mime="application/json", key=prefix + "download")
    else:
        st.caption("Create a note to export it.")
    st.divider()
    st.markdown("**Import**")
    uploaded = st.file_uploader("Notes JSON", type=["json"], key=f"{prefix}file_{rev}")
    include_import = st.checkbox("Also import included saved answers as history", value=False, key=f"{prefix}import_answers_{rev}")
    st.caption("Imported questions and notes are added to your account; existing notes are never overwritten.")
    if st.button("Import notes", disabled=uploaded is None, key=prefix + "import"):
        try:
            summary = _nt_import(uploaded.getvalue(), include_import)
        except (PermissionError, ValueError) as error:
            st.error(str(error))
        except sqlite3.Error:
            st.error("Could not import the file. No partial changes were committed.")
        else:
            st.session_state[prefix + "rev"] = rev + 1
            _nt_flash(owner, (
                f"Imported {summary['notes']} note(s): {summary['created_questions']} new question(s), "
                f"{summary['reused_questions']} reused, {summary['responses']} answer record(s)."
            ))
            st.rerun()


def _nt_page():
    from contextlib import closing
    owner = _nt_owner()
    st.markdown(_NTS_CSS, unsafe_allow_html=True)
    with st.container(key="nts_page"):
        st.header("Notes")
        message_key, error_key = _nt_message_keys(owner)
        message = st.session_state.pop(message_key, None)
        error = st.session_state.pop(error_key, None)
        if message:
            st.success(message)
        if error:
            st.error(error)
        with closing(get_db_connection()) as conn, conn:
            _nt_schema(conn)
        st.caption("Build question templates, fill one before each bet, and share note templates as JSON.")
        fill, templates, questions, share = st.tabs(["Fill note", "Note templates", "Questions", "Share"])
        with fill:
            _nt_fill_tab(owner)
        with templates:
            _nt_notes_tab(owner)
        with questions:
            _nt_questions_tab(owner)
        with share:
            _nt_share_tab(owner)


# HORSE_BIRTHDAY_V1
_BD_MIN_DATE = (1980, 1, 1)


def _bd_parse(value):
    from datetime import date, datetime
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value).strip().replace("/", "-")[:10])
    except ValueError:
        return None


def _bd_days(birthday, race_day):
    born, race = _bd_parse(birthday), _bd_parse(race_day)
    if born is None or race is None or race < born:
        return None
    return (race - born).days


def _bd_age_text(days):
    return f"{days:,} days (about {days / 365.25:.1f} years)"


def _bd_connect():
    conn = get_db_connection()
    conn.execute(
        "CREATE TABLE IF NOT EXISTS horse_birthdays ("
        "owner_id INTEGER NOT NULL, horse_id INTEGER NOT NULL, birthday TEXT NOT NULL, "
        "updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, PRIMARY KEY (owner_id, horse_id))"
    )
    return conn


def _bd_map(owner_id):
    from contextlib import closing
    with closing(_bd_connect()) as conn:
        rows = conn.execute(
            "SELECT b.horse_id AS horse_id, b.birthday AS birthday FROM horse_birthdays b "
            "JOIN horses h ON h.id = b.horse_id AND h.owner_id = b.owner_id WHERE b.owner_id = ?",
            (owner_id,),
        ).fetchall()
    result = {}
    for row in rows:
        day = _bd_parse(row["birthday"])
        if day is not None:
            result[row["horse_id"]] = day
    return result


def _bd_get(owner_id, horse_id):
    return _bd_map(owner_id).get(horse_id) if horse_id is not None else None


def _bd_set(owner_id, horse_id, birthday):
    from contextlib import closing
    from datetime import date
    day = _bd_parse(birthday)
    if day is None:
        raise ValueError("Enter a valid birthday.")
    if day < date(*_BD_MIN_DATE) or day > date.today():
        raise ValueError("Birthday must be between 1980-01-01 and today.")
    with closing(_bd_connect()) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        if conn.execute("SELECT 1 FROM horses WHERE id = ? AND owner_id = ?", (horse_id, owner_id)).fetchone() is None:
            raise ValueError("The horse is no longer registered.")
        conn.execute(
            "INSERT INTO horse_birthdays (owner_id, horse_id, birthday) VALUES (?, ?, ?) "
            "ON CONFLICT(owner_id, horse_id) DO UPDATE SET birthday = excluded.birthday, "
            "updated_at = CURRENT_TIMESTAMP",
            (owner_id, horse_id, day.isoformat()),
        )


def _bd_clear(owner_id, horse_id):
    from contextlib import closing
    with closing(_bd_connect()) as conn, conn:
        conn.execute("DELETE FROM horse_birthdays WHERE owner_id = ? AND horse_id = ?", (owner_id, horse_id))


def _bd_age_state(owner_id):
    return {
        "from": (f"bd_age_widget_from_{owner_id}", f"bd_age_stored_from_{owner_id}"),
        "to": (f"bd_age_widget_to_{owner_id}", f"bd_age_stored_to_{owner_id}"),
        "exact": (f"bd_exact_{owner_id}_birthday_days", f"bd_age_stored_exact_{owner_id}"),
    }


def _bd_age_range(owner_id):
    values = {}
    for name, (widget, stored) in _bd_age_state(owner_id).items():
        values[name] = st.session_state[widget] if widget in st.session_state else st.session_state.get(stored)
    minimum, maximum, exact = values["from"], values["to"], bool(values["exact"])
    if exact and minimum is not None:
        maximum = minimum
    return minimum, maximum


def _bd_review_filter_controls(owner_id):
    state = _bd_age_state(owner_id)
    for widget, stored in state.values():
        if widget not in st.session_state and st.session_state.get(stored) is not None:
            st.session_state[widget] = st.session_state[stored]
    st.markdown("**Days Since Horse Birthday (on race day)**")
    exact = _bd_exact_checkbox(owner_id, "birthday_days")
    minimum = st.number_input("From Days Since Birthday", min_value=0, max_value=36500, value=None, step=1,
                              placeholder="Example: 567", key=state["from"][0])
    maximum = st.number_input("To Days Since Birthday", min_value=0, max_value=36500, value=None, step=1,
                              placeholder="Example: 765", key=state["to"][0], disabled=exact)
    st.session_state[state["from"][1]] = minimum
    st.session_state[state["to"][1]] = maximum
    st.session_state[state["exact"][1]] = exact
    _rs_range_slider(owner_id, 'Days Since Birthday range slider', state['from'][0], state['to'][0], 'birthday_days', exact_name='birthday_days')
    summary = st.session_state.get(f"bd_age_summary_{owner_id}")
    if summary is not None and summary[3]:
        matched, total, unknown, _ = summary
        st.caption(f"{matched} of {total} checklists match. {unknown} without a usable birthday are excluded. "
                   "This range applies to the first and second filter.")
    else:
        st.caption("Leave both fields empty to show all checklists.")



def _bd_review_checklists(owner_id, checklists, show_controls=True):
    if show_controls:
        with st.expander("🎂 Days since horse birthday (on race day)", expanded=True):
            _bd_review_filter_controls(owner_id)
    minimum, maximum = _bd_age_range(owner_id)
    total = len(checklists)
    summary_key = f"bd_age_summary_{owner_id}"
    if minimum is None and maximum is None:
        st.session_state[summary_key] = (total, total, 0, False)
        return checklists
    if minimum is not None and maximum is not None and minimum > maximum:
        st.warning("Days since birthday: From is greater than To, so no checklist can match.")
        st.session_state[summary_key] = (0, total, 0, True)
        return []
    birthdays = _bd_birthday_map_cached(owner_id)
    low = minimum if minimum is not None else 0
    high = maximum if maximum is not None else 10 ** 9
    parsed = {}
    matched = []
    unknown = 0
    born_for = birthdays.get
    for item in checklists:
        born = born_for(item.get("horse_id"))
        if born is None:
            unknown += 1
            continue
        raw = item.get("date_of_race")
        if raw in parsed:
            race = parsed[raw]
        else:
            race = parsed[raw] = _bd_parse(raw)
        if race is None or race < born:
            unknown += 1
            continue
        if low <= (race - born).days <= high:
            matched.append(item)
    st.session_state[summary_key] = (len(matched), total, unknown, True)
    return matched





def _bd_race_birthday_input(owner_id, horse_name, race_date, key):
    from datetime import date
    name = " ".join(str(horse_name or "").split())
    horse_id = find_template_item_id("horse", owner_id, name) if name else None
    template_birthday = _bd_get(owner_id, horse_id)
    if template_birthday is not None and template_birthday > date.today():
        template_birthday = None
    token_key = key + "_prefill"
    token = (name.casefold(), template_birthday)
    if st.session_state.get(token_key) != token:
        st.session_state[key] = template_birthday
        st.session_state[token_key] = token
    birthday = st.date_input(
        "Horse Birthday (optional)", value=None, min_value=date(*_BD_MIN_DATE), max_value=date.today(),
        key=key, help="Filled from the Horses birthday when available. It is saved to the horse when the checklist is saved.",
    )
    if birthday is None:
        st.caption("Enter a birthday to calculate days since birthday on race day.")
    elif race_date is None:
        st.caption("Choose the race date to calculate days since birthday.")
    elif birthday > race_date:
        st.error("Horse birthday is after the race date.")
    else:
        st.caption("Days since birthday on race day: " + _bd_age_text((race_date - birthday).days))
    st.session_state["_bd_pending"] = {"owner": owner_id, "birthday": birthday, "race_date": race_date}
    return birthday


def _bd_add_checklist(function, *args, **kwargs):
    pending = st.session_state.get("_bd_pending") or {}
    owner_id = kwargs.get("owner_id", args[0] if args else None)
    horse_id = kwargs.get("horse_id", args[1] if len(args) > 1 else None)
    birthday = pending.get("birthday") if pending.get("owner") == owner_id else None
    race_date = pending.get("race_date")
    if birthday is not None and race_date is not None and birthday > race_date:
        return (False, "Horse birthday cannot be after the race date.")
    previous = st.session_state.get("_pw_pending") or {}
    previous_weight = previous.get("value") if previous.get("owner") == owner_id else None
    result = function(*args, **kwargs)
    saved = isinstance(result, (tuple, list)) and result and result[0] is True
    if birthday is not None and horse_id is not None and saved:
        try:
            _bd_set(owner_id, horse_id, birthday)
        except Exception as error:
            st.warning(f"The checklist was saved, but the horse birthday could not be saved: {error}")
    if saved and previous_weight:
        try:
            _pw_after_add(owner_id, horse_id, kwargs.get("date_of_race"), previous_weight)
        except Exception as error:
            st.warning(f"The checklist was saved, but the previous weight could not be saved: {error}")
    return result









# HORSE_BIRTHDAY_TEMPLATE_V1
def _bd_success(result):
    return isinstance(result, (tuple, list)) and bool(result) and result[0] is True


def _bd_call_values(names, args, kwargs):
    values = dict(zip(names, args))
    values.update({key: value for key, value in kwargs.items() if key in names})
    return values


def _bd_template_birthday_field(template_type, owner_id, item_id):
    from datetime import date
    if template_type != "horse":
        return
    current = _bd_get(owner_id, item_id)
    key = f"bd_tpl_date_{owner_id}_{item_id}_{current.isoformat() if current else 'none'}"
    typed = st.date_input(
        "Birthday (optional)", value=current, min_value=date(*_BD_MIN_DATE), max_value=date.today(),
        key=key, format="YYYY/MM/DD",
        help="Type a date such as 2022/03/15 or choose it from the calendar. It is saved when you press Update.",
    )
    if typed is not None:
        st.caption("Days since birthday today: " + _bd_age_text((date.today() - typed).days))
    if current is not None:
        st.checkbox("Remove saved birthday when I press Update", key=key + "_remove")


def _bd_template_add_birthday_field(template_type, owner_id):
    from datetime import date
    if template_type != "horse":
        return
    st.date_input(
        "Birthday (optional)", value=None, min_value=date(*_BD_MIN_DATE), max_value=date.today(),
        key=f"bd_tpl_add_date_{owner_id}", format="YYYY/MM/DD",
        help="Type a date such as 2022/03/15. It is saved with the new horse.",
    )


def _bd_template_update(function, *args, **kwargs):
    result = function(*args, **kwargs)
    values = _bd_call_values(("template_type", "item_id", "owner_id", "new_value"), args, kwargs)
    if values.get("template_type") != "horse" or not _bd_success(result):
        return result
    owner_id, item_id = values.get("owner_id"), values.get("item_id")
    if owner_id is None or item_id is None:
        return result
    try:
        current = _bd_get(owner_id, item_id)
        key = f"bd_tpl_date_{owner_id}_{item_id}_{current.isoformat() if current else 'none'}"
        if st.session_state.get(key + "_remove"):
            _bd_clear(owner_id, item_id)
        else:
            typed = st.session_state.get(key)
            if typed is not None and typed != current:
                _bd_set(owner_id, item_id, typed)
    except Exception as error:
        st.warning(f"The horse was updated, but the birthday could not be saved: {error}")
    return result


def _bd_template_add(function, *args, **kwargs):
    result = function(*args, **kwargs)
    values = _bd_call_values(("template_type", "owner_id", "value"), args, kwargs)
    if values.get("template_type") != "horse" or not _bd_success(result):
        return result
    owner_id = values.get("owner_id")
    typed = st.session_state.get(f"bd_tpl_add_date_{owner_id}")
    if owner_id is None or typed is None:
        return result
    try:
        horse_id = find_template_item_id("horse", owner_id, values.get("value"))
        if horse_id is not None:
            _bd_set(owner_id, horse_id, typed)
    except Exception as error:
        st.warning(f"The horse was added, but the birthday could not be saved: {error}")
    return result


# SEARCH_FROM_AS_TO_V1
def _bd_exact_key(owner_id, name):
    return f"bd_exact_{owner_id}_{name}"


def _bd_exact_checked(owner_id, name):
    return bool(st.session_state.get(_bd_exact_key(owner_id, name), False))


def _bd_exact_checkbox(owner_id, name):
    return st.checkbox(
        "Use From value as To value", key=_bd_exact_key(owner_id, name),
        help="Searches for exactly the From value. The To field is ignored while this is checked.",
    )


def _bd_exact_value(owner_id, name, from_value, to_value):
    if _bd_exact_checked(owner_id, name) and from_value is not None:
        return from_value
    return to_value


# BIRTHDAY_REVIEW_PANEL_V1
def _bd_side_by_side_css():
    st.markdown(
        "<style>[class*='st-key-bd_side_'] [data-testid='stHorizontalBlock']{flex-wrap:nowrap !important;gap:.75rem;}"
        "[class*='st-key-bd_side_'] [data-testid='stColumn']{min-width:0 !important;}</style>",
        unsafe_allow_html=True,
    )


# HORSE_BIRTHDAY_TEMPLATE_FORM_V1
def _bd_template_form_birthday(owner_id, horse_name, key_base=None):
    from datetime import date
    name = " ".join(str(horse_name or "").split())
    key = f"{key_base}_birthday" if key_base else f"bd_ht_date_{owner_id}"
    horse_id = find_template_item_id("horse", owner_id, name) if name else None
    current = _bd_get(owner_id, horse_id) if horse_id is not None else None
    if key not in st.session_state:
        st.session_state[key] = current
    typed = st.date_input(
        "Horse birthday", value=None, min_value=date(*_BD_MIN_DATE), max_value=date.today(),
        key=key, format="YYYY/MM/DD",
        help="Type a date such as 2022/03/15. It is saved with the horse when you save the template "
        "and fills the Race Checklist when this horse is selected.",
    )
    remove = False
    if typed is not None:
        st.caption("Days since birthday today: " + _bd_age_text((date.today() - typed).days))
    if current is not None:
        remove = st.checkbox("Remove saved birthday", key=key + "_remove")
    return None if remove else typed, remove



def _bd_template_queue(owner_id, horse_name, form_value):
    birthday, remove = form_value if isinstance(form_value, tuple) else (form_value, False)
    name = " ".join(str(horse_name or "").split())
    if name and (birthday is not None or remove):
        st.session_state["_bd_ht_pending"] = {"owner": owner_id, "name": name, "birthday": birthday, "remove": remove}


def _bd_template_flush(rerun=False):
    pending = st.session_state.get("_bd_ht_pending")
    if not pending:
        return
    applied = False
    try:
        horse_id = find_template_item_id("horse", pending["owner"], pending["name"])
        if horse_id is None:
            pending["age"] = pending.get("age", 0) + 1
            if pending["age"] >= 4:
                st.session_state.pop("_bd_ht_pending", None)
            return
        st.session_state.pop("_bd_ht_pending", None)
        if pending["remove"]:
            _bd_clear(pending["owner"], horse_id)
            applied = True
        elif pending["birthday"] is not None:
            _bd_set(pending["owner"], horse_id, pending["birthday"])
            applied = True
    except Exception as error:
        st.session_state.pop("_bd_ht_pending", None)
        st.warning(f"The horse template was saved, but the birthday could not be saved: {error}")
        return
    if applied and rerun:
        st.rerun()


# HORSE_TEMPLATE_BIRTHDAY_PROXY_V1
import functools as _bd_functools


def _bd_template_page_active(real):
    page = real.session_state.get("app_navigation_page")
    if page is None:
        return True
    text = str(page).casefold()
    return "horse" in text and "template" in text


def _bd_widget_label(args, kwargs):
    label = args[0] if args else kwargs.get("label")
    return " ".join(label.split()).casefold() if isinstance(label, str) else ""


class _BdTemplateStreamlit:
    def __init__(self, real):
        object.__setattr__(self, "_bd_real", real)
        object.__setattr__(self, "_bd_horse", None)
        object.__setattr__(self, "_bd_form", (None, False))

    def __getattr__(self, name):
        value = getattr(self._bd_real, name)
        if name == "selectbox" and callable(value) and _bd_template_page_active(self._bd_real):
            return self._bd_wrap_horse_field(value)
        if name in ("button", "form_submit_button") and callable(value) and _bd_template_page_active(self._bd_real):
            return self._bd_wrap_save_button(value)
        return value

    def __setattr__(self, name, value):
        setattr(self._bd_real, name, value)

    def __dir__(self):
        return dir(self._bd_real)

    def _bd_wrap_horse_field(self, function):
        proxy = self

        @_bd_functools.wraps(function)
        def wrapper(*args, **kwargs):
            result = function(*args, **kwargs)
            if _bd_widget_label(args, kwargs) == "horse":
                owner_id = proxy._bd_real.session_state.get("user_id")
                object.__setattr__(proxy, "_bd_horse", result)
                if owner_id is not None:
                    object.__setattr__(proxy, "_bd_form", _bd_template_form_birthday(owner_id, result, kwargs.get("key")))
            return result

        return wrapper

    def _bd_wrap_save_button(self, function):
        proxy = self

        @_bd_functools.wraps(function)
        def wrapper(*args, **kwargs):
            result = function(*args, **kwargs)
            if result and _bd_widget_label(args, kwargs) == "save template":
                owner_id = proxy._bd_real.session_state.get("user_id")
                if owner_id is not None:
                    _bd_template_queue(owner_id, proxy._bd_horse, proxy._bd_form)
            return result

        return wrapper



def _bd_template_streamlit(real):
    return real if isinstance(real, _BdTemplateStreamlit) else _BdTemplateStreamlit(real)


# BIRTHDAY_SEARCH_PERFORMANCE_V1
def _bd_birthday_map_cached(owner_id):
    from contextlib import closing
    with closing(_bd_connect()) as conn:
        stamp = tuple(conn.execute(
            "SELECT COUNT(*), COALESCE(MAX(updated_at), ''), COALESCE(SUM(CAST(REPLACE(birthday, '-', '') AS INTEGER)), 0) "
            "FROM horse_birthdays WHERE owner_id = ?", (owner_id,)).fetchone())
    key = f"bd_map_cache_{owner_id}"
    cached = st.session_state.get(key)
    if cached is not None and cached[0] == stamp:
        return cached[1]
    mapping = _bd_map(owner_id)
    st.session_state[key] = (stamp, mapping)
    return mapping


def _bd_reset_search_options(owner_id, scope):
    names = [f"{scope}_{field}" for field in ("bracket", "horse", "weight", "weight_change", "distance", "previous_distance")]
    if scope == "first":
        names += ["birthday_days", "previous_weight"]
    for name in names:
        try:
            st.session_state[_bd_exact_key(owner_id, name)] = False
        except Exception:
            pass
    if scope == "first":
        for widget, stored in _bd_age_state(owner_id).values():
            st.session_state[stored] = None
            try:
                st.session_state[widget] = False if "exact" in widget else None
            except Exception:
                pass
        for name, (widget, stored) in _pw_filter_state(owner_id).items():
            st.session_state[stored] = None
            try:
                st.session_state[widget] = False if name in ("enable", "exact") else None
            except Exception:
                pass
        st.session_state.pop(f"bd_age_summary_{owner_id}", None)



# EDITOR_TEMPLATE_LOADERS_V1
_BD_HT_TARGETS = {
    "horse_id": ("horse", "horse_name"),
    "horse_owner_id": ("horse_owner", "horse_owner_name"),
    "breeding_farm_id": ("breeding_farm", "breeding_farm_name"),
    "stallion_id": ("stallion", "stallion_name"),
    "broodmare_sire_id": ("stallion", "stallion_name"),
    "trainer_id": ("trainer", "trainer_name"),
    "breeding_region_id": ("breeding_region", "breeding_region_name"),
}


def _bd_ht_field(column):
    name = str(column).casefold()
    if name in ("id", "owner_id") or name.endswith("_at"):
        return None
    if "broodmare" in name or "dam_sire" in name:
        return "broodmare_sire_id"
    if "region" in name:
        return "breeding_region_id"
    if "breeding" in name or "farm" in name:
        return "breeding_farm_id"
    if "trainer" in name:
        return "trainer_id"
    if "stallion" in name:
        return "stallion_id"
    if "horse" in name and "owner" in name:
        return "horse_owner_id"
    if name in ("horse", "horse_id", "horse_name"):
        return "horse_id"
    if "owner" in name:
        return "horse_owner_id"
    return None


def _bd_ht_discover(conn):
    best = None
    for (table,) in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'").fetchall():
        lowered = table.casefold()
        if "horse" not in lowered or "template" not in lowered or "race" in lowered:
            continue
        columns = [row[1] for row in conn.execute(f'PRAGMA table_info("{table}")').fetchall()]
        mapping = {}
        for column in columns:
            field = _bd_ht_field(column)
            if field and field not in mapping:
                mapping[field] = column
        if "horse_id" in mapping and (best is None or len(mapping) > len(best[2])):
            label = next((c for c in columns if c.casefold() in ("template_name", "name", "title", "label")), None)
            best = (table, "owner_id" if "owner_id" in columns else None, mapping, label)
    return best


def _bd_ht_templates(owner_id):
    from contextlib import closing
    with closing(get_db_connection()) as conn:
        found = _bd_ht_discover(conn)
        if found is None:
            return None, []
        table, owner_column, mapping, label_column = found
        sql = f'SELECT * FROM "{table}"'
        params = ()
        if owner_column:
            sql += f' WHERE "{owner_column}" = ?'
            params = (owner_id,)
        rows = [dict(row) for row in conn.execute(sql, params).fetchall()]
    names = {}
    for field, (kind, name_column) in _BD_HT_TARGETS.items():
        if kind not in names:
            names[kind] = {item["id"]: str(item[name_column]).strip() for item in get_template_items(kind, owner_id)}
    templates = []
    for row in rows:
        resolved = {}
        for field, column in mapping.items():
            value = row.get(column)
            kind = _BD_HT_TARGETS[field][0]
            if value is None or value == "":
                continue
            if str(column).casefold().endswith("_id") or isinstance(value, int):
                resolved[field] = names.get(kind, {}).get(value)
            else:
                resolved[field] = str(value).strip()
        resolved = {field: name for field, name in resolved.items() if name}
        if "horse_id" not in resolved:
            continue
        title = str(row.get(label_column) or "").strip() if label_column else ""
        label = title or resolved["horse_id"]
        extras = [resolved[f] for f in ("trainer_id", "horse_owner_id") if f in resolved]
        if extras:
            label += " — " + ", ".join(extras)
        templates.append({"id": row.get("id", len(templates)), "label": label, "values": resolved})
    return table, templates


def _bd_horse_template_load(owner_id, entry_id, label_by_id_key):
    flash = f"bd_editor_tpl_notice_{owner_id}_{entry_id}"
    try:
        _, templates = _bd_ht_templates(owner_id)
        chosen = st.session_state.get(label_by_id_key)
        template = next((t for t in templates if t["id"] == chosen), None)
        if template is None:
            raise ValueError("The horse template is unavailable. Select it again.")
        for field, name in template["values"].items():
            st.session_state[_crf_key(owner_id, entry_id, field)] = name
        st.session_state[flash] = f"Loaded horse template: {template['label']}. Click Update Checklist to save."
    except Exception as error:
        st.session_state[flash] = f"Could not load the horse template: {error}"


def _bd_horse_template_loader(owner_id, entry):
    entry_id = entry["id"]
    notice = st.session_state.pop(f"bd_editor_tpl_notice_{owner_id}_{entry_id}", None)
    if notice:
        st.info(notice)
    table, templates = _bd_ht_templates(owner_id)
    with st.expander("Load Horse Template into This Checklist", expanded=False):
        if table is None:
            st.info("The horse template storage was not recognized in the database.")
            return
        if not templates:
            st.info("Create a horse template first.")
            return
        choice_key = f"bd_editor_tpl_choice_{owner_id}_{entry_id}"
        st.selectbox("Horse template", [t["id"] for t in templates], index=None, key=choice_key,
                     format_func=lambda value: next((t["label"] for t in templates if t["id"] == value), str(value)),
                     placeholder="Select a horse template")
        st.caption("Fills horse, owner, breeding farm, stallion, broodmare sire and trainer. Nothing is saved until you click Update Checklist.")
        st.button("Load into Checklist Editor", key=f"bd_editor_tpl_load_{owner_id}_{entry_id}",
                  disabled=st.session_state.get(choice_key) is None,
                  on_click=_bd_horse_template_load, args=(owner_id, entry_id, choice_key))


def _bd_editor_template_loaders(owner_id, entry):
    toggle = f"bd_editor_tpl_toggle_{owner_id}_{entry['id']}"
    if not st.checkbox("Use a horse template or race template", key=toggle,
                       help="Loads template values into this editor. Nothing is saved until you click Update Checklist."):
        return
    _bd_horse_template_loader(owner_id, entry)
    race_loader = globals().get("_rf_venue_editor_loader")
    if callable(race_loader):
        race_loader(owner_id, entry)


# EDITOR_BIRTHDAY_V1
def _bd_editor_birthday_input(owner_id, entry, race_date):
    from datetime import date
    entry_id = entry["id"]
    key = f"bd_edit_birthday_{owner_id}_{entry_id}"
    if key not in st.session_state:
        name = st.session_state.get(_crf_key(owner_id, entry_id, "horse_id"))
        name = " ".join(str(name or "").split())
        horse_id = find_template_item_id("horse", owner_id, name) if name else entry.get("horse_id")
        mapper = globals().get("_bd_birthday_map_cached")
        birthdays = mapper(owner_id) if callable(mapper) else None
        saved = (birthdays.get(horse_id) if birthdays is not None else _bd_get(owner_id, horse_id)) if horse_id is not None else None
        st.session_state[key] = saved if saved is not None and saved <= date.today() else None
    birthday = st.date_input(
        "Horse Birthday (optional)", value=None, min_value=date(*_BD_MIN_DATE), max_value=date.today(),
        key=key, format="YYYY/MM/DD",
        help="Saved to the horse when you click Update Checklist. Change it here to correct the birthday later.",
    )
    if birthday is None:
        st.caption("Enter a birthday to calculate days since birthday on race day.")
    elif race_date is None:
        st.caption("Choose the race date to calculate days since birthday.")
    elif birthday > race_date:
        st.error("Horse birthday is after the race date.")
    else:
        st.caption("Days since birthday on race day: " + _bd_age_text((race_date - birthday).days)
                   + " (recalculated when you press Update Checklist)")
    return birthday


def _bd_editor_save_birthday(owner_id, entry_id, birthday):
    from contextlib import closing
    key = f"bd_edit_birthday_{owner_id}_{entry_id}"
    try:
        if birthday is not None:
            with closing(get_db_connection()) as conn:
                row = conn.execute("SELECT horse_id FROM checklists WHERE id = ? AND owner_id = ?", (entry_id, owner_id)).fetchone()
            horse_id = row["horse_id"] if row else None
            if horse_id is not None and _bd_get(owner_id, horse_id) != birthday:
                _bd_set(owner_id, horse_id, birthday)
    except Exception as error:
        st.warning(f"The checklist was updated, but the horse birthday could not be saved: {error}")
    try:
        st.session_state.pop(key, None)
    except Exception:
        pass


# PREVIOUS_WEIGHT_V1
def _pw_ensure_column():
    if st.session_state.get("_pw_column_ready"):
        return
    from contextlib import closing
    with closing(get_db_connection()) as conn, conn:
        columns = {row[1] for row in conn.execute("PRAGMA table_info(checklists)").fetchall()}
        if "previous_horse_weight" not in columns:
            conn.execute("ALTER TABLE checklists ADD COLUMN previous_horse_weight REAL")
    st.session_state["_pw_column_ready"] = True


def _pw_number(value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return 0.0
    return number if number == number else 0.0


def _pw_link(weight_key, previous_key, change_key, source):
    weight = _pw_number(st.session_state.get(weight_key))
    previous = _pw_number(st.session_state.get(previous_key))
    change = _pw_number(st.session_state.get(change_key))
    auto_key = previous_key + "_auto"
    auto = st.session_state.get(auto_key)
    if source == "weight":
        if weight > 0 and previous > 0 and change == 0 and auto is not None and abs(previous - auto) < 1e-9:
            previous = weight
            st.session_state[auto_key] = weight
        elif weight > 0 and previous > 0:
            change = weight - previous
        elif weight > 0 and change != 0 and weight - change > 0:
            previous = weight - change
        elif weight > 0 and change == 0:
            previous = weight
            st.session_state[auto_key] = weight
    elif source == "previous":
        st.session_state.pop(auto_key, None)
        if previous > 0 and weight > 0:
            change = weight - previous
        elif previous > 0 and change != 0 and previous + change > 0:
            weight = previous + change
    else:
        st.session_state.pop(auto_key, None)
        if weight > 0 and weight - change > 0:
            previous = weight - change
        elif previous > 0 and previous + change > 0:
            weight = previous + change
    limit = lambda value, low, high: min(high, max(low, round(value, 1)))
    st.session_state[weight_key] = limit(weight, 0.0, 999.9)
    st.session_state[previous_key] = limit(previous, 0.0, 999.9)
    st.session_state[change_key] = limit(change, -999.9, 999.9)

def _pw_resolve(weight, previous, change):
    weight, previous, change = _pw_number(weight), _pw_number(previous), _pw_number(change)
    if weight > 0 and previous > 0:
        change = round(weight - previous, 1)
    elif weight > 0 and change != 0 and weight - change > 0:
        previous = round(weight - change, 1)
    elif weight > 0 and change == 0:
        previous = round(weight, 1)
    return previous, change

def _pw_race_previous_input(registration_key):
    value = st.number_input(
        "Previous Weight (kg) (optional)", min_value=0.0, max_value=999.9, value=0.0, step=0.1,
        key=registration_key("previous_horse_weight"), on_change=_pw_link,
        args=(registration_key("horse_weight"), registration_key("previous_horse_weight"),
              registration_key("weight_change"), "previous"),
        help="Weight at the previous race. With Horse Weight it calculates Weight Change; with Weight Change and Horse Weight it is filled automatically.",
    )
    st.session_state["_pw_pending"] = {"owner": st.session_state.get("user_id"), "value": value}
    return value


def _pw_after_add(owner_id, horse_id, race_date, value):
    from contextlib import closing
    if not value or value <= 0 or not race_date:
        return
    _pw_ensure_column()
    with closing(get_db_connection()) as conn, conn:
        row = conn.execute(
            "SELECT id FROM checklists WHERE owner_id = ? AND date_of_race = ? AND horse_id IS ? ORDER BY id DESC LIMIT 1",
            (owner_id, str(race_date), horse_id)).fetchone()
        if row is not None:
            conn.execute("UPDATE checklists SET previous_horse_weight = ? WHERE id = ? AND owner_id = ?",
                         (round(float(value), 1), row[0], owner_id))




def _pw_editor_keys(owner_id, entry_id):
    return {name: f"pw_edit_{owner_id}_{entry_id}_{name}" for name in ("weight", "previous", "change")}


def _pw_editor_previous_input(owner_id, entry):
    from contextlib import closing
    keys = _pw_editor_keys(owner_id, entry["id"])
    if keys["previous"] not in st.session_state:
        _pw_ensure_column()
        with closing(get_db_connection()) as conn:
            row = conn.execute("SELECT previous_horse_weight FROM checklists WHERE id = ? AND owner_id = ?",
                               (entry["id"], owner_id)).fetchone()
        st.session_state[keys["previous"]] = float(row[0]) if row and row[0] else None
    return st.number_input(
        "Previous Weight (kg) (optional)", min_value=0.0, max_value=999.9, value=None, step=0.1, key=keys["previous"],
        help="Press Update Checklist to calculate the missing one of Horse Weight, Previous Weight and Weight Change.")


def _pw_save(owner_id, entry_id, previous):
    from contextlib import closing
    try:
        _pw_ensure_column()
        value = round(_pw_number(previous), 1)
        with closing(get_db_connection()) as conn, conn:
            conn.execute("UPDATE checklists SET previous_horse_weight = ? WHERE id = ? AND owner_id = ?",
                         (value if value > 0 else None, entry_id, owner_id))
    except Exception as error:
        st.warning(f"The checklist was updated, but the previous weight could not be saved: {error}")
    for key in _pw_editor_keys(owner_id, entry_id).values():
        try:
            st.session_state.pop(key, None)
        except Exception:
            pass


def _pw_filter_state(owner_id):
    return {
        "enable": (f"pw_enable_{owner_id}", f"pw_stored_enable_{owner_id}"),
        "from": (f"pw_from_{owner_id}", f"pw_stored_from_{owner_id}"),
        "to": (f"pw_to_{owner_id}", f"pw_stored_to_{owner_id}"),
        "exact": (_bd_exact_key(owner_id, "previous_weight"), f"pw_stored_exact_{owner_id}"),
    }


def _pw_filter_values(owner_id):
    values = {}
    for name, (widget, stored) in _pw_filter_state(owner_id).items():
        values[name] = st.session_state[widget] if widget in st.session_state else st.session_state.get(stored)
    low, high = values["from"], values["to"]
    if values["exact"] and low is not None:
        high = low
    return bool(values["enable"]), low, high


def _pw_review_filter_controls(owner_id):
    state = _pw_filter_state(owner_id)
    for widget, stored in state.values():
        if widget not in st.session_state and st.session_state.get(stored) is not None:
            st.session_state[widget] = st.session_state[stored]
    with st.container(key="bd_side_previous_weight"):
        _bd_side_by_side_css()
        columns = st.columns(2)
        with columns[0]:
            enable = st.checkbox("Enable Previous Weight filter", key=state["enable"][0])
        with columns[1]:
            exact = _bd_exact_checkbox(owner_id, "previous_weight")
    low = st.number_input("From Previous Weight (kg)", min_value=0.0, max_value=999.9, value=None, step=0.1,
                          key=state["from"][0], disabled=not enable)
    high = st.number_input("To Previous Weight (kg)", min_value=0.0, max_value=999.9, value=None, step=0.1,
                           key=state["to"][0], disabled=(not enable) or exact)
    st.session_state[state["enable"][1]] = enable
    st.session_state[state["from"][1]] = low
    st.session_state[state["to"][1]] = high
    st.session_state[state["exact"][1]] = exact
    _rs_range_slider(owner_id, "Previous Weight range slider (kg)", state["from"][0], state["to"][0], "previous_weight", disabled=not enable, exact_name="previous_weight")


def _pw_review_checklists(owner_id, checklists):
    from contextlib import closing
    enabled, low, high = _pw_filter_values(owner_id)
    if not enabled or (low is None and high is None):
        return checklists
    if low is not None and high is not None and low > high:
        st.warning("Previous Weight: From is greater than To, so no checklist can match.")
        return []
    _pw_ensure_column()
    with closing(get_db_connection()) as conn:
        weights = {row[0]: row[1] for row in conn.execute(
            "SELECT id, previous_horse_weight FROM checklists WHERE owner_id = ? AND previous_horse_weight IS NOT NULL",
            (owner_id,)).fetchall()}
    lower = -1.0 if low is None else round(float(low), 1) - 0.0001
    upper = 10 ** 6 if high is None else round(float(high), 1) + 0.0001
    get_weight = weights.get
    return [item for item in checklists if (value := get_weight(item.get("id"))) is not None and lower <= value <= upper]


# TOP3_HEATMAPS_V1
_HM_ODDS_EDGES = ((0, "Under 2.0"), (2, "2.0-2.9"), (3, "3.0-3.9"), (4, "4.0-4.9"), (5, "5.0-6.9"),
                  (7, "7.0-9.9"), (10, "10-14.9"), (15, "15-19.9"), (20, "20-29.9"), (30, "30-49.9"), (50, "50+"))


def _hm_odds_bucket(value):
    label = _HM_ODDS_EDGES[0][1]
    for edge, name in _HM_ODDS_EDGES:
        if value >= edge:
            label = name
    return label


def _hm_distance_buckets(values):
    distinct = sorted(set(values))
    if len(distinct) <= 30:
        return {value: f"{value}m" for value in distinct}, [f"{value}m" for value in distinct]
    mapping = {value: f"{value // 200 * 200}-{value // 200 * 200 + 199}m" for value in distinct}
    order = sorted(set(mapping.values()), key=lambda label: int(label.split("-")[0]))
    return mapping, order


# HEATMAP_LIGHT_MODE_V1
def _hm_cell_style(alpha):
    def mix(channel):
        return round(255 + (channel - 255) * alpha)

    red, green, blue = mix(59), mix(130), mix(246)

    def linear(value):
        value = value / 255
        return value / 12.92 if value <= 0.03928 else ((value + 0.055) / 1.055) ** 2.4

    luminance = 0.2126 * linear(red) + 0.7152 * linear(green) + 0.0722 * linear(blue)
    white_contrast = 1.05 / (luminance + 0.05)
    dark_contrast = (luminance + 0.05) / (0.009 + 0.05)
    colour = "#ffffff" if white_contrast > dark_contrast else "#0f172a"
    return f"background:rgb({red},{green},{blue});color:{colour}"

# HEATMAP_TOOLTIPS_V1
def _hmt_pairs(title, headline, entries, with_distance):
    from datetime import date

    def numbers(key):
        return [e.get(key) for e in entries
                if isinstance(e.get(key), (int, float)) and not isinstance(e.get(key), bool)]

    def average(key):
        values = numbers(key)
        return sum(values) / len(values) if values else None

    prize, interval, distance = average("prize"), average("interval_days"), average("distance")
    dates = [d for d in (_ct_date(e.get("date_of_race")) for e in entries) if d is not None]
    latest = max(dates, default=None)
    pairs = [("Cell", title)] + list(headline) + [
        ("Top-3 records used", str(len(entries))),
        ("Avg prize (top 3)", f"¥{prize:,.0f}" if prize is not None else "N/A"),
        ("Avg days since last race (top 3)", f"{interval:,.0f} days" if interval is not None else "N/A"),
        ("Days since latest top 3", f"{(date.today() - latest).days} days ago ({latest.isoformat()})" if latest else "N/A"),
    ]
    if with_distance:
        pairs.append(("Avg distance (top 3)", f"{distance:,.0f} m" if distance is not None else "N/A"))
    return pairs


def _hmt_attr(title, headline, entries, with_distance):
    import json
    from html import escape
    return escape(json.dumps([[a, b] for a, b in _hmt_pairs(title, headline, entries, with_distance)], ensure_ascii=False), quote=True)


def _hmt_page(table):
    script = (
        "(function(){var panel=document.getElementById('info');var body=document.getElementById('info-body');"
        "var close=document.getElementById('info-close');var selected=null;var pinned=false;"
        "function hide(){if(selected){selected.classList.remove('sel');selected=null;}pinned=false;panel.style.display='none';}"
        "function place(el){var r=el.getBoundingClientRect();var w=panel.offsetWidth||280;var h=panel.offsetHeight||220;"
        "var vw=window.innerWidth||document.documentElement.clientWidth||600;var vh=window.innerHeight||document.documentElement.clientHeight||400;"
        "var left=Math.min(Math.max(4,r.left+r.width/2-w/2),Math.max(4,vw-w-4));"
        "var top=r.bottom+6;if(top+h>vh-4){top=r.top-h-6;}top=Math.min(Math.max(4,top),Math.max(4,vh-h-4));"
        "panel.style.left=left+'px';panel.style.top=top+'px';}"
        "function show(el,pin){var data;try{data=JSON.parse(el.getAttribute('data-info'));}catch(e){return;}"
        "if(selected){selected.classList.remove('sel');}selected=el;el.classList.add('sel');pinned=!!pin;"
        "body.textContent='';data.forEach(function(pair){var row=document.createElement('div');row.className='row';"
        "var key=document.createElement('span');key.className='key';key.textContent=pair[0];"
        "var value=document.createElement('span');value.className='value';value.textContent=pair[1];"
        "row.appendChild(key);row.appendChild(value);body.appendChild(row);});"
        "panel.style.pointerEvents=pinned?'auto':'none';panel.style.display='block';place(el);}"
        "document.addEventListener('click',function(event){var target=event.target;"
        "var cell=target&&target.closest?target.closest('.cell'):null;"
        "if(cell){show(cell,true);}else if(target===close){hide();}"
        "else if(!(panel.contains&&panel.contains(target))){hide();}});"
        "var canHover=window.matchMedia&&window.matchMedia('(hover: hover)').matches;"
        "if(canHover){document.addEventListener('mouseover',function(event){if(pinned){return;}"
        "var cell=event.target&&event.target.closest?event.target.closest('.cell'):null;if(cell&&cell!==selected){show(cell,false);}});"
        "document.addEventListener('mouseout',function(event){if(pinned){return;}"
        "var next=event.relatedTarget;var cell=next&&next.closest?next.closest('.cell'):null;if(!cell){hide();}});}"
        "})();"
    )
    style = (
        "body{margin:0;padding:4px;background:transparent;color:#0f172a;font-family:-apple-system,Segoe UI,sans-serif}"
        ".cell{cursor:pointer;-webkit-tap-highlight-color:transparent;touch-action:manipulation}"
        ".cell.sel{outline:3px solid #f59e0b;outline-offset:-3px}"
        "#info{display:none;position:fixed;z-index:10;width:290px;max-width:calc(100vw - 8px);box-sizing:border-box;"
        "padding:8px 28px 8px 10px;border:1px solid #64748b;border-radius:10px;background:#1e293b;"
        "box-shadow:0 6px 18px rgba(0,0,0,.45);font-size:13px;line-height:1.4;color:#cbd5e1}"
        "#info-close{position:absolute;top:2px;right:4px;width:26px;height:26px;border:0;background:transparent;"
        "color:#94a3b8;font-size:20px;line-height:26px;cursor:pointer;padding:0}"
        ".row{display:flex;gap:8px;padding:1px 0}.key{min-width:112px;max-width:112px;color:#94a3b8}"
        ".value{color:#f8fafc;font-weight:600;word-break:break-word}"
    )
    return ('<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<style>{style}</style></head><body>{table}"
            '<div id="info" role="dialog" aria-live="polite"><button id="info-close" type="button" aria-label="Close">&times;</button>'
            f'<div id="info-body"></div></div><script>{script}</script></body></html>')

def _hm_draw(title, rows, order, axis_title, groups=None, with_distance=True):
    from html import escape
    import streamlit.components.v1 as components
    groups = groups or {}
    cells = {(row["Place"], row[axis_title]): row for row in rows}
    peak = max([row["Records"] for row in rows] + [1])
    places = ("1st", "2nd", "3rd")
    head = "".join(f'<th style="padding:6px 8px;text-align:center;font-weight:600;white-space:nowrap;background:#f1f5f9;color:#0f172a;border:1px solid #cbd5e1;">{escape(label)}</th>' for label in order)
    body = []
    for place in places:
        tds = []
        for label in order:
            row = cells.get((place, label), {"Records": 0, "Share": 0.0})
            count = row["Records"]
            alpha = 0.06 + 0.84 * count / peak if count else 0.04
            entries = groups.get((place, label), [])
            extra = ""
            if entries:
                info = _hmt_attr(f"{place} | {label}", [(axis_title, label), ("Place", place), ("Records", f"{count} ({row['Share']:.1%} of top 3)")], entries, with_distance)
                extra = f' class="cell" data-info="{info}"'
            tds.append(f'<td{extra} style="{_hm_cell_style(alpha)};text-align:center;'
                       f'padding:10px 8px;border:1px solid #cbd5e1;min-width:44px">{count if count else ""}</td>')
        body.append(f'<tr><th style="padding:6px 10px;text-align:left;white-space:nowrap;background:#f1f5f9;color:#0f172a;border:1px solid #cbd5e1;">{place}</th>{"".join(tds)}</tr>')
    totals = []
    for label in order:
        count = sum(cells.get((place, label), {"Records": 0})["Records"] for place in places)
        entries = [e for place in places for e in groups.get((place, label), [])]
        extra = ""
        if entries:
            info = _hmt_attr(f"Top 3 | {label}", [(axis_title, label), ("Top-3 finishes", str(count))], entries, with_distance)
            extra = f' class="cell" data-info="{info}"'
        totals.append(f'<td{extra} style="text-align:center;padding:6px 8px;background:#f1f5f9;color:#0f172a;border:1px solid #cbd5e1;border-top:2px solid #64748b">{count if count else ""}</td>')
    body.append(f'<tr><th style="padding:6px 10px;text-align:left;background:#f1f5f9;color:#0f172a;border:1px solid #cbd5e1;border-top:2px solid #64748b">Top 3</th>{"".join(totals)}</tr>')
    st.markdown(f"**{escape(title)}**")
    st.caption("Hover (PC) or tap a number for average prize, days since latest top 3 and more.")
    table = (
        '<div style="overflow-x:auto"><table style="border-collapse:collapse;width:100%;font-size:13px;color:#0f172a">'
        f'<thead><tr><th style="background:#f1f5f9;border:1px solid #cbd5e1"></th>{head}</tr></thead><tbody>{"".join(body)}</tbody></table></div>'
    )
    components.html(_hmt_page(table), height=int(max(340, 90 + 48 * (len(places) + 1))), scrolling=False)
def _hm_records(owner_id, kind, first, second, second_enabled):
    use_second = False
    if second_enabled:
        use_second = st.checkbox("Use second-filter results for this heatmap", value=False,
                                 key=f"review_heatmap_{kind}_second_{owner_id}")
    records = second if use_second and second is not None else first
    top3 = [e for e in records if str(e.get("finished_place") or "").strip() in ("1", "2", "3")]
    return top3, ("Second filter" if use_second else "First filter"), len(records)


def _hm_distance(owner_id, first, second=None, second_enabled=False):
    if not st.checkbox("Show top-three distance heatmap", value=False, key=f"review_heatmap_distance_visible_{owner_id}"):
        return
    top3, scope, total = _hm_records(owner_id, "distance", first, second, second_enabled)
    usable = [(e, e.get("distance")) for e in top3 if isinstance(e.get("distance"), (int, float)) and e.get("distance") > 0]
    if not usable:
        st.info("No first-, second- or third-place finishers with a distance match these conditions.")
        return
    mapping, order = _hm_distance_buckets([int(d) for _, d in usable])
    names = {"1": "1st", "2": "2nd", "3": "3rd"}
    counts = {(names[str(e["finished_place"]).strip()], mapping[int(d)]): 0 for e, d in usable}
    for e, d in usable:
        counts[(names[str(e["finished_place"]).strip()], mapping[int(d)])] += 1
    groups = {}
    for e, d in usable:
        groups.setdefault((names[str(e["finished_place"]).strip()], mapping[int(d)]), []).append(e)
    rows = [{"Place": place, "Distance": label, "Records": counts.get((place, label), 0),
             "Share": counts.get((place, label), 0) / len(usable),
             "Label": str(counts.get((place, label), 0)) if counts.get((place, label), 0) else ""}
            for place in ("1st", "2nd", "3rd") for label in order]
    totals = {}
    for (place, label), n in counts.items():
        totals[label] = totals.get(label, 0) + n
    best = max(totals, key=totals.get)
    st.caption(f"{scope}: {len(usable)} top-three finishes of {total} matching records. Most top-three finishes: {best} ({totals[best]}). "
               f"{len(top3) - len(usable)} top-three records without a distance are excluded. Each record is one checklist.")
    _hm_draw("Top-three finishes by distance", rows, order, "Distance", groups=groups, with_distance=False)

def _hm_odds(owner_id, first, second=None, second_enabled=False):
    if not st.checkbox("Show top-three odds heatmap", value=False, key=f"review_heatmap_odds_visible_{owner_id}"):
        return
    top3, scope, total = _hm_records(owner_id, "odds", first, second, second_enabled)
    usable = [e for e in top3 if isinstance(e.get("odds"), (int, float)) and e.get("odds") > 0]
    if not usable:
        st.info("No first-, second- or third-place finishers with odds match these conditions.")
        return
    order = [name for _, name in _HM_ODDS_EDGES]
    names = {"1": "1st", "2": "2nd", "3": "3rd"}
    counts = {}
    groups = {}
    for e in usable:
        key = (names[str(e["finished_place"]).strip()], _hm_odds_bucket(float(e["odds"])))
        counts[key] = counts.get(key, 0) + 1
        groups.setdefault(key, []).append(e)
    rows = [{"Place": place, "Odds": label, "Records": counts.get((place, label), 0),
             "Share": counts.get((place, label), 0) / len(usable),
             "Label": str(counts.get((place, label), 0)) if counts.get((place, label), 0) else ""}
            for place in ("1st", "2nd", "3rd") for label in order]
    totals = {}
    for (place, label), n in counts.items():
        totals[label] = totals.get(label, 0) + n
    best = max(totals, key=totals.get)
    st.caption(f"{scope}: {len(usable)} top-three finishes of {total} matching records. Most top-three finishes at odds {best} ({totals[best]}). "
               f"{len(top3) - len(usable)} top-three records without odds are excluded.")
    _hm_draw("Top-three finishes by odds", rows, order, "Odds", groups=groups, with_distance=True)

def _hm_render(owner_id, first, second=None, second_enabled=False):
    _hm_distance(owner_id, first, second, second_enabled)
    _hm_odds(owner_id, first, second, second_enabled)


# TOP3_VENUE_HEATMAP_V1
def _hm_venue_heat(value, peak):
    alpha = 0.04 + 0.86 * (value / peak if peak else 0.0) if value else 0.04
    return _hm_cell_style(alpha)

def _hm_venue(owner_id, first, second=None, second_enabled=False):
    from html import escape
    if not st.checkbox("Show top-three venue heatmap", value=False, key=f"review_heatmap_venue_visible_{owner_id}"):
        return
    use_second = False
    if second_enabled:
        use_second = st.checkbox("Use second-filter results for the venue heatmap", value=False,
                                 key=f"review_heatmap_venue_second_{owner_id}")
    records = second if use_second and second is not None else first
    minimum = int(st.number_input("Minimum finished races per venue", min_value=1, max_value=1000, value=3, step=1,
                                  key=f"review_heatmap_venue_minimum_{owner_id}",
                                  help="Venues with fewer finished races are hidden because their rates are unreliable."))
    stats, members = {}, {}
    for entry in records:
        place = str(entry.get("finished_place") or "").strip()
        if not place.isdecimal():
            continue
        name = str(entry.get("venue_name") or "").strip() or "No venue selected"
        row = stats.setdefault(name, [0, 0, 0, 0])
        row[0] += 1
        if place in ("1", "2", "3"):
            row[int(place)] += 1
            members.setdefault(name, {"1": [], "2": [], "3": []})[place].append(entry)
    shown = {name: row for name, row in stats.items() if row[0] >= minimum}
    scope = "Second filter" if use_second else "First filter"
    if not shown:
        st.info(f"No venue has {minimum} or more finished races under these conditions.")
        return
    ordered = sorted(shown.items(), key=lambda item: (-(sum(item[1][1:]) / item[1][0]), -item[1][0], item[0].casefold()))
    peaks = {"runs": max(row[0] for _, row in ordered), "count": max(max(row[1:]) for _, row in ordered),
             "top3": max(sum(row[1:]) for _, row in ordered)}
    best = ordered[0]
    st.caption(f"{scope}: {len(ordered)} venue(s) with {minimum}+ finished races, sorted by top-three rate. "
               f"Highest: {best[0]} ({sum(best[1][1:]) / best[1][0]:.0%} of {best[1][0]} races). "
               f"{len(stats) - len(shown)} venue(s) hidden. Only records with a finished place are counted.")
    head = "".join(f'<th style="padding:6px 8px;text-align:center;white-space:nowrap;background:#f1f5f9;color:#0f172a;border:1px solid #cbd5e1;">{label}</th>'
                   for label in ("Races", "1st", "2nd", "3rd", "Top 3", "Win rate", "Top-3 rate"))
    body = []
    for name, (runs, one, two, three) in ordered:
        top3 = one + two + three
        cells = [(runs, str(runs), peaks["runs"]), (one, str(one), peaks["count"]), (two, str(two), peaks["count"]),
                 (three, str(three), peaks["count"]), (top3, str(top3), peaks["top3"]),
                 (one / runs, f"{one / runs:.0%}", 1.0), (top3 / runs, f"{top3 / runs:.0%}", 1.0)]
        by_place = members.get(name, {"1": [], "2": [], "3": []})
        top_entries = by_place["1"] + by_place["2"] + by_place["3"]
        scopes = [top_entries, by_place["1"], by_place["2"], by_place["3"], top_entries, by_place["1"], top_entries]
        tds = []
        for column, ((value, text, peak), entries) in enumerate(zip(cells, scopes)):
            extra = ""
            if entries:
                label = ("Races", "1st", "2nd", "3rd", "Top 3", "Win rate", "Top-3 rate")[column]
                info = _hmt_attr(f"{name} | {label}", [("Venue", name), (label, text), ("Finished races", str(runs))], entries, True)
                extra = f' class="cell" data-info="{info}"'
            tds.append(f'<td{extra} style="{_hm_venue_heat(value, peak)};text-align:center;padding:9px 8px;'
                       f'border:1px solid #cbd5e1;min-width:52px">{escape(text)}</td>')
        tds = "".join(tds)
        body.append(f'<tr><th style="padding:6px 10px;text-align:left;white-space:nowrap;background:#f1f5f9;color:#0f172a;border:1px solid #cbd5e1;">{escape(name)}</th>{tds}</tr>')
    import streamlit.components.v1 as components
    st.markdown("**Top-three finishes by venue**")
    st.caption("Hover (PC) or tap a number for average prize, days since latest top 3 and more (based on the venue's top-three records).")
    table = (
        '<div style="overflow-x:auto"><table style="border-collapse:collapse;width:100%;font-size:13px;color:#0f172a">'
        f'<thead><tr><th style="background:#f1f5f9;border:1px solid #cbd5e1"></th>{head}</tr></thead><tbody>{"".join(body)}</tbody></table></div>'
    )
    components.html(_hmt_page(table), height=int(max(340, 90 + 48 * (len(ordered) + 1))), scrolling=False)
# CONDITION_TIMELINE_V1
def _ct_date(value):
    parser = globals().get("parse_race_date")
    if callable(parser):
        return parser(value)
    from datetime import date
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def _ct_render(owner_id, first, second=None, second_enabled=False):
    if not st.checkbox("Show condition timeline by distance", value=False, key=f"review_condition_timeline_visible_{owner_id}"):
        return
    from html import escape
    import streamlit.components.v1 as components
    use_second = False
    if second_enabled:
        use_second = st.checkbox("Use second-filter results for the condition timeline", value=False,
                                 key=f"review_condition_timeline_second_{owner_id}")
    records = second if use_second and second is not None else first
    points = []
    for entry in records:
        day = _ct_date(entry.get("date_of_race"))
        distance = entry.get("distance")
        if day is None or not isinstance(distance, (int, float)) or distance <= 0:
            continue
        place = str(entry.get("finished_place") or "").strip()
        points.append((day, int(distance), int(place) if place.isdecimal() else None, entry))
    scope = "Second filter" if use_second else "First filter"
    if not points:
        st.info("No dated records with a distance match the current conditions.")
        return
    points.sort(key=lambda item: item[0])
    cap = 3000
    trimmed = max(0, len(points) - cap)
    points = points[-cap:]
    distances = sorted({p[1] for p in points})
    left, right, top, bottom, band = 70, 150, 16, 34, 44
    width, height = 940, top + bottom + band * len(distances)
    plot = width - left - right
    first_day, last_day = points[0][0], points[-1][0]
    span = max((last_day - first_day).days, 1)
    x_of = lambda day: left + plot * ((day - first_day).days / span if span else 0.5)
    rows = {distance: index for index, distance in enumerate(distances)}
    groups = {}
    for day, distance, place, entry in points:
        groups.setdefault((distance, day), []).append((place, entry))
    parts = [f'<svg viewBox="0 0 {width} {height}" xmlns="http://www.w3.org/2000/svg" style="width:100%;height:auto;display:block" role="img" '
             f'aria-label="Timeline of races by distance">']
    summary = {distance: [0, 0, 0] for distance in distances}
    for (distance, day), items in groups.items():
        for place, _ in items:
            summary[distance][0] += 1
            if place is not None:
                summary[distance][1] += 1
                summary[distance][2] += 1 if place <= 3 else 0
    for distance, index in rows.items():
        y = top + band * index + band / 2
        runs, finished, hits = summary[distance]
        rate = f"{hits}/{finished} top 3 ({hits / finished:.0%})" if finished else "no finished places"
        parts.append(f'<line x1="{left}" x2="{width - right}" y1="{y:.1f}" y2="{y:.1f}" stroke="#334155" stroke-width="1"/>')
        parts.append(f'<text x="{left - 8}" y="{y + 4:.1f}" text-anchor="end" fill="#f8fafc" font-size="12">{distance}m</text>')
        parts.append(f'<text x="{width - right + 10}" y="{y + 4:.1f}" fill="#cbd5e1" font-size="11">{escape(rate)}</text>')
    for step in range(6):
        day = first_day.fromordinal(first_day.toordinal() + round(span * step / 5))
        x = x_of(day)
        parts.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{top}" y2="{height - bottom + 6}" stroke="#1e293b" stroke-width="1"/>')
        parts.append(f'<text x="{x:.1f}" y="{height - 10}" text-anchor="middle" fill="#cbd5e1" font-size="11">{day.strftime("%Y-%m-%d")}</text>')
    for (distance, day), items in sorted(groups.items(), key=lambda item: item[0][1]):
        count = len(items)
        for index, (place, entry) in enumerate(sorted(items, key=lambda item: (item[0] is None, item[0] or 0))):
            y = top + band * rows[distance] + band / 2 + (index - (count - 1) / 2) * min(8, (band - 12) / max(count, 1))
            colour = "#34d399" if place is not None and place <= 3 else ("#94a3b8" if place is not None else "none")
            stroke = "#f8fafc" if place is None else "#0f172a"
            label = f"{day.isoformat()} | {distance}m | " + (f"finished {place}" if place is not None else "no finished place")
            horse = str(entry.get("horse_name") or "").strip()
            if horse:
                label += f" | {horse}"
            parts.append(f'<circle cx="{x_of(day):.1f}" cy="{y:.1f}" r="5" fill="{colour}" stroke="{stroke}" stroke-width="1.2"><title>{escape(label)}</title></circle>')
            parts.append(f'<circle class="hit" cx="{x_of(day):.1f}" cy="{y:.1f}" r="11" fill="transparent" data-info="{_ct_info_attr(_ct_entry_pairs(entry, day, place))}"></circle>')
    parts.append("</svg>")
    legend = ('<div style="display:flex;gap:16px;flex-wrap:wrap;font-size:12px;color:#cbd5e1;margin:6px 0 2px">'
              '<span><span style="color:#34d399">&#9679;</span> top 3 finish (condition paid off)</span>'
              '<span><span style="color:#94a3b8">&#9679;</span> 4th or lower (condition met, no top 3)</span>'
              '<span><span style="color:#f8fafc">&#9675;</span> no finished place recorded</span></div>')
    html = _ct_touch_page("Condition timeline by distance", legend, "".join(parts))
    st.caption(f"{scope}: each dot is a race that met the current conditions, placed by race date and distance. "
               f"Rows on the right show how often races at that distance finished in the top three, so you can decide whether "
               f"a distance matters or can be ignored." + (f" The oldest {trimmed} record(s) are not drawn." if trimmed else ""))
    components.html(html, height=int(max(height + 90, 300)), scrolling=False)



# CONDITION_TIMELINE_VENUE_V1
def _ct_render_venue(owner_id, first, second=None, second_enabled=False):
    if not st.checkbox("Show condition timeline by venue", value=False, key=f"review_condition_timeline_venue_visible_{owner_id}"):
        return
    from html import escape
    import streamlit.components.v1 as components
    use_second = False
    if second_enabled:
        use_second = st.checkbox("Use second-filter results for the venue timeline", value=False,
                                 key=f"review_condition_timeline_venue_second_{owner_id}")
    records = second if use_second and second is not None else first
    points = []
    for entry in records:
        day = _ct_date(entry.get("date_of_race"))
        if day is None:
            continue
        place = str(entry.get("finished_place") or "").strip()
        venue = str(entry.get("venue_name") or "").strip() or "No venue selected"
        points.append((day, venue, int(place) if place.isdecimal() else None, entry))
    scope = "Second filter" if use_second else "First filter"
    if not points:
        st.info("No dated records match the current conditions.")
        return
    points.sort(key=lambda item: item[0])
    cap = 3000
    trimmed = max(0, len(points) - cap)
    points = points[-cap:]
    counts = {}
    for _, venue, _, _ in points:
        counts[venue] = counts.get(venue, 0) + 1
    venues = sorted(counts, key=lambda name: (-counts[name], name.casefold()))[:25]
    hidden = len(counts) - len(venues)
    shown = set(venues)
    points = [p for p in points if p[1] in shown]
    left, right, top, bottom, band = 120, 150, 16, 34, 44
    width, height = 940, top + bottom + band * len(venues)
    plot = width - left - right
    first_day, last_day = points[0][0], points[-1][0]
    span = max((last_day - first_day).days, 1)
    x_of = lambda day: left + plot * ((day - first_day).days / span)
    rows = {venue: index for index, venue in enumerate(venues)}
    groups = {}
    for day, venue, place, entry in points:
        groups.setdefault((venue, day), []).append((place, entry))
    summary = {venue: [0, 0] for venue in venues}
    for (venue, day), items in groups.items():
        for place, _ in items:
            if place is not None:
                summary[venue][0] += 1
                summary[venue][1] += 1 if place <= 3 else 0
    parts = [f'<svg viewBox="0 0 {width} {height}" xmlns="http://www.w3.org/2000/svg" style="width:100%;height:auto;display:block" '
             f'role="img" aria-label="Timeline of races by venue">']
    for venue, index in rows.items():
        y = top + band * index + band / 2
        finished, hits = summary[venue]
        rate = f"{hits}/{finished} top 3 ({hits / finished:.0%})" if finished else "no finished places"
        name = venue if len(venue) <= 16 else venue[:15] + "…"
        parts.append(f'<line x1="{left}" x2="{width - right}" y1="{y:.1f}" y2="{y:.1f}" stroke="#334155" stroke-width="1"/>')
        parts.append(f'<text x="{left - 8}" y="{y + 4:.1f}" text-anchor="end" fill="#f8fafc" font-size="12"><title>{escape(venue)}</title>{escape(name)}</text>')
        parts.append(f'<text x="{width - right + 10}" y="{y + 4:.1f}" fill="#cbd5e1" font-size="11">{escape(rate)}</text>')
    for step in range(6):
        day = first_day.fromordinal(first_day.toordinal() + round(span * step / 5))
        x = x_of(day)
        parts.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{top}" y2="{height - bottom + 6}" stroke="#1e293b" stroke-width="1"/>')
        parts.append(f'<text x="{x:.1f}" y="{height - 10}" text-anchor="middle" fill="#cbd5e1" font-size="11">{day.strftime("%Y-%m-%d")}</text>')
    for (venue, day), items in sorted(groups.items(), key=lambda item: item[0][1]):
        count = len(items)
        for index, (place, entry) in enumerate(sorted(items, key=lambda item: (item[0] is None, item[0] or 0))):
            y = top + band * rows[venue] + band / 2 + (index - (count - 1) / 2) * min(8, (band - 12) / max(count, 1))
            colour = "#34d399" if place is not None and place <= 3 else ("#94a3b8" if place is not None else "none")
            stroke = "#f8fafc" if place is None else "#0f172a"
            label = f"{day.isoformat()} | {venue} | " + (f"finished {place}" if place is not None else "no finished place")
            horse = str(entry.get("horse_name") or "").strip()
            if horse:
                label += f" | {horse}"
            parts.append(f'<circle cx="{x_of(day):.1f}" cy="{y:.1f}" r="5" fill="{colour}" stroke="{stroke}" stroke-width="1.2"><title>{escape(label)}</title></circle>')
            parts.append(f'<circle class="hit" cx="{x_of(day):.1f}" cy="{y:.1f}" r="11" fill="transparent" data-info="{_ct_info_attr(_ct_entry_pairs(entry, day, place))}"></circle>')
    parts.append("</svg>")
    legend = ('<div style="display:flex;gap:16px;flex-wrap:wrap;font-size:12px;color:#cbd5e1;margin:6px 0 2px">'
              '<span><span style="color:#34d399">&#9679;</span> top 3 finish (condition paid off)</span>'
              '<span><span style="color:#94a3b8">&#9679;</span> 4th or lower (condition met, no top 3)</span>'
              '<span><span style="color:#f8fafc">&#9675;</span> no finished place recorded</span></div>')
    html = _ct_touch_page("Condition timeline by venue", legend, "".join(parts))
    notes = []
    if trimmed:
        notes.append(f"The oldest {trimmed} record(s) are not drawn.")
    if hidden:
        notes.append(f"{hidden} venue(s) with the fewest races are hidden (25 rows maximum).")
    st.caption(f"{scope}: each dot is a race that met the current conditions, placed by race date and venue. Rows on the right show how often "
               f"races at that venue finished in the top three, so you can decide whether a venue matters or can be ignored. " + " ".join(notes))
    components.html(html, height=int(max(height + 90, 300)), scrolling=False)



# TIMELINE_TOUCH_DETAILS_V1
def _ct_entry_pairs(entry, day, place):
    odds = entry.get("odds")
    distance = entry.get("distance")
    return [
        ("Date", day.isoformat()),
        ("Venue", str(entry.get("venue_name") or "").strip()),
        ("Distance", f"{int(distance)}m" if isinstance(distance, (int, float)) and distance > 0 else ""),
        ("Race", str(entry.get("race_name") or "").strip()),
        ("Horse", str(entry.get("horse_name") or "").strip()),
        ("Jockey", str(entry.get("jockey_name") or "").strip()),
        ("Trainer", str(entry.get("trainer_name") or "").strip()),
        ("Odds", f"{odds:g}" if isinstance(odds, (int, float)) else ""),
        ("Finish", f"{place}" if place is not None else "No finished place recorded"),
    ]


def _ct_info_attr(pairs):
    import json
    from html import escape
    return escape(json.dumps([[label, str(value)] for label, value in pairs if value not in (None, "")], ensure_ascii=False), quote=True)


# TIMELINE_POPUP_DETAILS_V1
def _ct_touch_page(heading, legend, svg):
    from html import escape
    script = (
        "(function(){var panel=document.getElementById('info');var body=document.getElementById('info-body');"
        "var close=document.getElementById('info-close');var svg=document.querySelector('svg');var ring=null;"
        "function hide(){if(ring){ring.remove();ring=null;}panel.style.display='none';}"
        "function place(el){var r=el.getBoundingClientRect();var w=panel.offsetWidth||250;var h=panel.offsetHeight||190;"
        "var vw=window.innerWidth||document.documentElement.clientWidth||600;var vh=window.innerHeight||document.documentElement.clientHeight||400;"
        "var left=Math.min(Math.max(4,r.left+r.width/2-w/2),Math.max(4,vw-w-4));"
        "var top=r.bottom+8;if(top+h>vh-4){top=r.top-h-8;}top=Math.min(Math.max(4,top),Math.max(4,vh-h-4));"
        "panel.style.left=left+'px';panel.style.top=top+'px';}"
        "function show(el){var data;try{data=JSON.parse(el.getAttribute('data-info'));}catch(e){return;}"
        "if(ring){ring.remove();}"
        "ring=document.createElementNS('http://www.w3.org/2000/svg','circle');"
        "ring.setAttribute('cx',el.getAttribute('cx'));ring.setAttribute('cy',el.getAttribute('cy'));ring.setAttribute('r','9');"
        "ring.setAttribute('fill','none');ring.setAttribute('stroke','#fbbf24');ring.setAttribute('stroke-width','2.5');"
        "ring.setAttribute('pointer-events','none');svg.appendChild(ring);"
        "body.textContent='';data.forEach(function(pair){var row=document.createElement('div');row.className='row';"
        "var key=document.createElement('span');key.className='key';key.textContent=pair[0];"
        "var value=document.createElement('span');value.className='value';value.textContent=pair[1];"
        "row.appendChild(key);row.appendChild(value);body.appendChild(row);});"
        "panel.style.display='block';place(el);}"
        "document.addEventListener('click',function(event){var target=event.target;"
        "if(target&&target.classList&&target.classList.contains('hit')){show(target);}"
        "else if(target===close){hide();}"
        "else if(!(panel.contains&&panel.contains(target))){hide();}});"
        "})();"
    )
    style = (
        "body{margin:0;padding:8px;background:#111827;color:#f8fafc;font-family:-apple-system,Segoe UI,sans-serif}"
        ".hit{cursor:pointer;-webkit-tap-highlight-color:transparent;touch-action:manipulation}"
        "#info{display:none;position:fixed;z-index:10;width:240px;max-width:calc(100vw - 8px);box-sizing:border-box;"
        "padding:8px 28px 8px 10px;border:1px solid #64748b;border-radius:10px;background:#1e293b;"
        "box-shadow:0 6px 18px rgba(0,0,0,.55);font-size:13px;line-height:1.4;color:#cbd5e1}"
        "#info-close{position:absolute;top:2px;right:4px;width:26px;height:26px;border:0;background:transparent;"
        "color:#94a3b8;font-size:20px;line-height:26px;cursor:pointer;padding:0}"
        ".row{display:flex;gap:8px}.key{min-width:58px;color:#94a3b8}.value{color:#f8fafc;font-weight:600;word-break:break-word}"
    )
    return ('<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<style>{style}</style></head><body>"
            f'<div style="font-weight:700;margin-bottom:4px">{escape(heading)}</div>{legend}{svg}'
            f'<div id="info" role="dialog" aria-live="polite"><button id="info-close" type="button" aria-label="Close">&times;</button>'
            f'<div id="info-body"></div></div><script>{script}</script></body></html>')



# BRACKET_HORSE_MATRIX_V1
def _mx_render(owner_id, first, second=None, second_enabled=False):
    if not st.checkbox("Show bracket and horse number matrix", value=False, key=f"review_matrix_visible_{owner_id}"):
        return
    from html import escape
    use_second = False
    if second_enabled:
        use_second = st.checkbox("Use second-filter results for the matrix", value=False,
                                 key=f"review_matrix_second_{owner_id}")
    records = second if use_second and second is not None else first
    mode_col, minimum_col = st.columns(2)
    with mode_col:
        mode = st.radio("Color by", ["Top-3 rate", "Top-3 count"], horizontal=True, key=f"review_matrix_mode_{owner_id}")
    with minimum_col:
        minimum = int(st.number_input("Minimum finished races per cell", min_value=1, max_value=1000, value=1, step=1,
                                      key=f"review_matrix_minimum_{owner_id}",
                                      help="Cells with fewer finished races are left blank because their rates are unreliable."))
    bracket_colours = {1: ("#ffffff", "#000000"), 2: ("#222222", "#ffffff"), 3: ("#dc3c3c", "#ffffff"), 4: ("#2d52aa", "#ffffff"),
                       5: ("#e4c93a", "#ffffff"), 6: ("#58ae49", "#ffffff"), 7: ("#de8a27", "#ffffff"), 8: ("#dd6179", "#ffffff")}
    cells, members, skipped = {}, {}, 0
    for entry in records:
        place = str(entry.get("finished_place") or "").strip()
        try:
            bracket = int(entry.get("bracket_number"))
            horse_number = int(entry.get("horse_number"))
        except (TypeError, ValueError):
            skipped += 1
            continue
        if not place.isdecimal() or bracket <= 0 or horse_number <= 0:
            skipped += 1
            continue
        cell = cells.setdefault((bracket, horse_number), [0, 0, 0, 0])
        members.setdefault((bracket, horse_number), []).append(entry)
        cell[0] += 1
        if place in ("1", "2", "3"):
            cell[int(place)] += 1
    scope = "Second filter" if use_second else "First filter"
    if not cells:
        st.info("No finished races with both a bracket number and a horse number match the current conditions.")
        return
    brackets = list(range(1, max(b for b, _ in cells) + 1))
    numbers = list(range(1, min(max(n for _, n in cells), 30) + 1))
    visible = {key: value for key, value in cells.items() if value[0] >= minimum and key[1] in numbers}
    row_totals = {b: [0, 0] for b in brackets}
    col_totals = {n: [0, 0] for n in numbers}
    for (b, n), value in cells.items():
        if n in col_totals:
            row_totals[b][0] += value[0]
            row_totals[b][1] += sum(value[1:])
            col_totals[n][0] += value[0]
            col_totals[n][1] += sum(value[1:])
    rates = [sum(v[1:]) / v[0] for v in visible.values()]
    counts = [sum(v[1:]) for v in visible.values()]
    peak = max(rates if mode == "Top-3 rate" else counts, default=0)

    def shade(value):
        alpha = 0.06 + 0.84 * (value / peak if peak else 0.0) if value else 0.06
        return f"rgba(59,130,246,{alpha:.2f})"

    def total_cell(runs, hits):
        text = f"{hits}/{runs}<br><span style='font-size:11px;opacity:.8'>{hits / runs:.0%}</span>" if runs else "&middot;"
        return (f'<td style="background:#0f172a;color:#cbd5e1;text-align:center;padding:6px 6px;border:1px solid #1e293b;'
                f'white-space:nowrap;font-size:12px">{text}</td>')

    head = "".join(f'<th style="padding:6px 6px;text-align:center;min-width:44px">{n}</th>' for n in numbers)
    head += '<th style="padding:6px 8px;text-align:center;white-space:nowrap">Bracket total</th>'
    body = []
    for b in brackets:
        tds = []
        for n in numbers:
            value = visible.get((b, n))
            if value is None:
                tds.append('<td style="background:#0f172a;color:#475569;text-align:center;border:1px solid #1e293b">&middot;</td>')
                continue
            runs, hits = value[0], sum(value[1:])
            metric = hits / runs if mode == "Top-3 rate" else hits
            tip = f"Bracket {b}, horse {n}: {hits} of {runs} in top 3 ({hits / runs:.0%}); 1st {value[1]}, 2nd {value[2]}, 3rd {value[3]}"
            info = _mxp_info_attr(f"Bracket {b}, horse {n}", members[(b, n)])
            tds.append(f'<td class="cell" data-info="{info}" title="{escape(tip)}" style="background:{shade(metric)};color:#f8fafc;text-align:center;padding:6px 6px;'
                       f'border:1px solid #1e293b;white-space:nowrap;font-size:12px">{hits}/{runs}<br>'
                       f'<span style="font-size:11px;opacity:.85">{hits / runs:.0%}</span></td>')
        background, colour = bracket_colours.get(b, ("#334155", "#ffffff"))
        body.append(f'<tr><th title="Bracket {b}" style="background:{background};color:{colour};text-align:center;padding:6px 14px;'
                    f'font-size:15px;border:1px solid #1e293b">{b}</th>{"".join(tds)}'
                    f'{total_cell(*row_totals[b])}</tr>')
    foot = "".join(total_cell(*col_totals[n]) for n in numbers)
    foot = f'<tr><th style="padding:6px 10px;text-align:left;white-space:nowrap">Horse total</th>{foot}<td></td></tr>'
    best = max(visible.items(), key=lambda item: (sum(item[1][1:]) / item[1][0], item[1][0]), default=None)
    note = ""
    if best is not None:
        note = (f" Highest rate: bracket {best[0][0]}, horse {best[0][1]} "
                f"({sum(best[1][1:]) / best[1][0]:.0%} of {best[1][0]} races).")
    st.caption(f"{scope}: rows are brackets, columns are horse numbers, and each cell shows top-three finishes / finished races. "
               f"Darker cells are higher by {mode.lower()}.{note}"
               + (f" {skipped} record(s) without a finished place, bracket or horse number are not counted." if skipped else ""))
    st.markdown("**Top-three finishes by bracket and horse number**")
    st.caption("Tap or click a cell for win rate, average prize, average distance and race timing.")
    import streamlit.components.v1 as components
    table = (
        '<div style="overflow-x:auto"><table style="border-collapse:collapse;font-size:13px;color:#f8fafc">'
        f'<thead><tr><th style="padding:6px 8px;text-align:center;font-size:11px;color:#94a3b8;white-space:nowrap">Bracket / Horse</th>{head}</tr></thead><tbody>{"".join(body)}{foot}</tbody></table></div>'
    )
    components.html(_mxp_page(table), height=int(max(300, 90 + 52 * (len(brackets) + 2))), scrolling=False)


# JOCKEY_VENUE_MATRIX_V1
def _jv_render(owner_id, first, second=None, second_enabled=False):
    if not st.checkbox("Show jockey and venue matrix", value=False, key=f"review_jockey_venue_visible_{owner_id}"):
        return
    from html import escape
    use_second = False
    if second_enabled:
        use_second = st.checkbox("Use second-filter results for the jockey and venue matrix", value=False,
                                 key=f"review_jockey_venue_second_{owner_id}")
    records = second if use_second and second is not None else first
    mode_col, cell_col, jockey_col, limit_col = st.columns(4)
    with mode_col:
        mode = st.radio("Color by", ["Top-3 rate", "Top-3 count"], key=f"review_jockey_venue_mode_{owner_id}")
    with cell_col:
        minimum = int(st.number_input("Minimum races per cell", min_value=1, max_value=1000, value=1, step=1,
                                      key=f"review_jockey_venue_cell_minimum_{owner_id}",
                                      help="Cells with fewer finished races are left blank because their rates are unreliable."))
    with jockey_col:
        jockey_minimum = int(st.number_input("Minimum races per jockey", min_value=1, max_value=1000, value=3, step=1,
                                             key=f"review_jockey_venue_jockey_minimum_{owner_id}"))
    with limit_col:
        jockey_limit = int(st.number_input("Maximum jockeys shown", min_value=1, max_value=200, value=20, step=1,
                                           key=f"review_jockey_venue_jockey_limit_{owner_id}"))
    cells, members, skipped = {}, {}, 0
    for entry in records:
        place = str(entry.get("finished_place") or "").strip()
        jockey = str(entry.get("jockey_name") or "").strip()
        venue = str(entry.get("venue_name") or "").strip()
        if not place.isdecimal() or not jockey or not venue:
            skipped += 1
            continue
        cell = cells.setdefault((jockey, venue), [0, 0, 0, 0])
        members.setdefault((jockey, venue), []).append(entry)
        cell[0] += 1
        if place in ("1", "2", "3"):
            cell[int(place)] += 1
    scope = "Second filter" if use_second else "First filter"
    if not cells:
        st.info("No finished races with both a jockey and a venue match the current conditions.")
        return
    jockey_totals, venue_totals = {}, {}
    for (jockey, venue), value in cells.items():
        for totals, key in ((jockey_totals, jockey), (venue_totals, venue)):
            row = totals.setdefault(key, [0, 0])
            row[0] += value[0]
            row[1] += sum(value[1:])
    eligible = [j for j, total in jockey_totals.items() if total[0] >= jockey_minimum]
    jockeys = sorted(eligible, key=lambda j: (-jockey_totals[j][0], j.casefold()))[:jockey_limit]
    if not jockeys:
        st.info(f"No jockey has {jockey_minimum} or more finished races under these conditions.")
        return
    shown = set(jockeys)
    venues = sorted(venue_totals, key=lambda v: (-venue_totals[v][0], v.casefold()))[:15]
    visible = {key: value for key, value in cells.items() if key[0] in shown and key[1] in venues and value[0] >= minimum}
    jockey_shown = {j: [sum(cells[(j, v)][0] for v in venues if (j, v) in cells),
                        sum(sum(cells[(j, v)][1:]) for v in venues if (j, v) in cells)] for j in jockeys}
    venue_shown = {v: [sum(cells[(j, v)][0] for j in jockeys if (j, v) in cells),
                       sum(sum(cells[(j, v)][1:]) for j in jockeys if (j, v) in cells)] for v in venues}
    rates = [sum(v[1:]) / v[0] for v in visible.values()]
    counts = [sum(v[1:]) for v in visible.values()]
    peak = max(rates if mode == "Top-3 rate" else counts, default=0)

    def shade(value):
        alpha = 0.06 + 0.84 * (value / peak if peak else 0.0) if value else 0.06
        return f"rgba(59,130,246,{alpha:.2f})"

    def total_cell(runs, hits):
        text = f"{hits}/{runs}<br><span style='font-size:11px;opacity:.8'>{hits / runs:.0%}</span>" if runs else "&middot;"
        return (f'<td style="background:#0f172a;color:#cbd5e1;text-align:center;padding:6px 6px;border:1px solid #1e293b;'
                f'white-space:nowrap;font-size:12px">{text}</td>')

    head = "".join(f'<th style="padding:6px 8px;text-align:center;white-space:nowrap;font-size:12px">{escape(v)}</th>' for v in venues)
    head += '<th style="padding:6px 8px;text-align:center;white-space:nowrap;font-size:12px">Jockey total</th>'
    body = []
    for jockey in jockeys:
        tds = []
        for venue in venues:
            value = visible.get((jockey, venue))
            if value is None:
                tds.append('<td style="background:#0f172a;color:#475569;text-align:center;border:1px solid #1e293b">&middot;</td>')
                continue
            runs, hits = value[0], sum(value[1:])
            metric = hits / runs if mode == "Top-3 rate" else hits
            tip = f"{jockey} at {venue}: {hits} of {runs} in top 3 ({hits / runs:.0%}); 1st {value[1]}, 2nd {value[2]}, 3rd {value[3]}"
            info = _mxp_info_attr(f"{jockey} at {venue}", members[(jockey, venue)])
            tds.append(f'<td class="cell" data-info="{info}" title="{escape(tip)}" style="background:{shade(metric)};color:#f8fafc;text-align:center;padding:6px 8px;'
                       f'border:1px solid #1e293b;white-space:nowrap;font-size:12px">{hits}/{runs}<br>'
                       f'<span style="font-size:11px;opacity:.85">{hits / runs:.0%}</span></td>')
        body.append(f'<tr><th style="padding:6px 10px;text-align:left;white-space:nowrap;font-size:13px">{escape(jockey)}</th>'
                    f'{"".join(tds)}{total_cell(*jockey_shown[jockey])}</tr>')
    foot = "".join(total_cell(*venue_shown[v]) for v in venues)
    foot = f'<tr><th style="padding:6px 10px;text-align:left;white-space:nowrap">Venue total</th>{foot}<td></td></tr>'
    best = max(visible.items(), key=lambda item: (sum(item[1][1:]) / item[1][0], item[1][0]), default=None)
    notes = []
    if best is not None:
        notes.append(f"Highest rate: {best[0][0]} at {best[0][1]} ({sum(best[1][1:]) / best[1][0]:.0%} of {best[1][0]} races).")
    if len(eligible) > len(jockeys):
        notes.append(f"{len(eligible) - len(jockeys)} more jockey(s) not shown (limit {jockey_limit}).")
    if len(venue_totals) > len(venues):
        notes.append(f"{len(venue_totals) - len(venues)} venue(s) with the fewest races not shown (15 columns maximum).")
    if skipped:
        notes.append(f"{skipped} record(s) without a finished place, jockey or venue are not counted.")
    st.caption(f"{scope}: rows are jockeys (most races first), columns are venues, and each cell shows top-three finishes / finished races. "
               f"Darker cells are higher by {mode.lower()}. " + " ".join(notes))
    st.markdown("**Top-three finishes by jockey and venue**")
    st.caption("Tap or click a cell for win rate, average prize, average distance and race timing.")
    import streamlit.components.v1 as components
    table = (
        '<div style="overflow-x:auto"><table style="border-collapse:collapse;font-size:13px;color:#f8fafc">'
        f'<thead><tr><th style="padding:6px 8px;text-align:center;font-size:11px;color:#94a3b8;white-space:nowrap">Jockey / Venue</th>{head}</tr></thead>'
        f'<tbody>{"".join(body)}{foot}</tbody></table></div>'
    )
    components.html(_mxp_page(table), height=int(max(300, 90 + 52 * (len(jockeys) + 2))), scrolling=False)



# MATRIX_CELL_POPUP_V1
def _mxp_number(entry, key):
    value = entry.get(key)
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def _mxp_pairs(title, entries):
    from datetime import date
    finished = [e for e in entries if str(e.get("finished_place") or "").strip().isdecimal()]
    runs = len(finished)
    wins = sum(1 for e in finished if str(e.get("finished_place")).strip() == "1")
    hits = sum(1 for e in finished if str(e.get("finished_place")).strip() in ("1", "2", "3"))

    def average(key, scale=None):
        values = [v for v in (_mxp_number(e, key) for e in finished) if v is not None]
        return sum(values) / len(values) if values else None

    def money(value):
        text = f"{value:,.1f}"
        return text[:-2] if text.endswith(".0") else text

    prize, distance, interval = average("prize"), average("distance"), average("interval_days")

    def mean_odds(items):
        values = [v for v in (_mxp_number(e, "odds") for e in items) if v is not None]
        return sum(values) / len(values) if values else None

    odds_all = mean_odds(finished)
    odds_top = mean_odds([e for e in finished if str(e.get("finished_place")).strip() in ("1", "2", "3")])
    today = date.today()
    top_dates = [d for d in (_ct_date(e.get("date_of_race")) for e in finished
                             if str(e.get("finished_place")).strip() in ("1", "2", "3")) if d is not None]
    latest = max(top_dates, default=None)
    return [
        ("Cell", title),
        ("Races", f"{runs} finished"),
        ("Win rate", f"{wins / runs:.0%} ({wins}/{runs})" if runs else "N/A"),
        ("Top 3", f"{hits / runs:.0%} ({hits}/{runs})" if runs else "N/A"),
        ("Avg odds", f"{odds_all:,.1f}" if odds_all is not None else "N/A"),
        ("Avg odds (top 3)", f"{odds_top:,.1f}" if odds_top is not None else "N/A"),
        ("Avg prize", money(prize) if prize is not None else "N/A"),
        ("Avg distance", f"{distance:,.0f} m" if distance is not None else "N/A"),
        ("Avg days since last race", f"{interval:,.0f} days" if interval is not None else "N/A"),
        ("Days since latest top 3", f"{(today - latest).days} days ago ({latest.isoformat()})" if latest else "No top 3 yet"),
    ]
def _mxp_info_attr(title, entries):
    import json
    from html import escape
    return escape(json.dumps([[a, b] for a, b in _mxp_pairs(title, entries)], ensure_ascii=False), quote=True)


def _mxp_page(table):
    script = (
        "(function(){var panel=document.getElementById('info');var body=document.getElementById('info-body');"
        "var close=document.getElementById('info-close');var selected=null;"
        "function hide(){if(selected){selected.classList.remove('sel');selected=null;}panel.style.display='none';}"
        "function place(el){var r=el.getBoundingClientRect();var w=panel.offsetWidth||260;var h=panel.offsetHeight||230;"
        "var vw=window.innerWidth||document.documentElement.clientWidth||600;var vh=window.innerHeight||document.documentElement.clientHeight||400;"
        "var left=Math.min(Math.max(4,r.left+r.width/2-w/2),Math.max(4,vw-w-4));"
        "var top=r.bottom+6;if(top+h>vh-4){top=r.top-h-6;}top=Math.min(Math.max(4,top),Math.max(4,vh-h-4));"
        "panel.style.left=left+'px';panel.style.top=top+'px';}"
        "function show(el){var data;try{data=JSON.parse(el.getAttribute('data-info'));}catch(e){return;}"
        "if(selected){selected.classList.remove('sel');}selected=el;el.classList.add('sel');"
        "body.textContent='';data.forEach(function(pair){var row=document.createElement('div');row.className='row';"
        "var key=document.createElement('span');key.className='key';key.textContent=pair[0];"
        "var value=document.createElement('span');value.className='value';value.textContent=pair[1];"
        "row.appendChild(key);row.appendChild(value);body.appendChild(row);});"
        "panel.style.display='block';place(el);}"
        "document.addEventListener('click',function(event){var target=event.target;"
        "var cell=target&&target.closest?target.closest('.cell'):null;"
        "if(cell){show(cell);}else if(target===close){hide();}"
        "else if(!(panel.contains&&panel.contains(target))){hide();}});"
        "})();"
    )
    style = (
        "body{margin:0;padding:8px;background:#111827;color:#f8fafc;font-family:-apple-system,Segoe UI,sans-serif}"
        ".cell{cursor:pointer;-webkit-tap-highlight-color:transparent;touch-action:manipulation}"
        ".cell.sel{outline:3px solid #fbbf24;outline-offset:-3px}"
        "#info{display:none;position:fixed;z-index:10;width:270px;max-width:calc(100vw - 8px);box-sizing:border-box;"
        "padding:8px 28px 8px 10px;border:1px solid #64748b;border-radius:10px;background:#1e293b;"
        "box-shadow:0 6px 18px rgba(0,0,0,.55);font-size:13px;line-height:1.4;color:#cbd5e1}"
        "#info-close{position:absolute;top:2px;right:4px;width:26px;height:26px;border:0;background:transparent;"
        "color:#94a3b8;font-size:20px;line-height:26px;cursor:pointer;padding:0}"
        ".row{display:flex;gap:8px;padding:1px 0}.key{min-width:96px;max-width:96px;color:#94a3b8}"
        ".value{color:#f8fafc;font-weight:600;word-break:break-word}"
    )
    return ('<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<style>{style}</style></head><body>{table}"
            '<div id="info" role="dialog" aria-live="polite"><button id="info-close" type="button" aria-label="Close">&times;</button>'
            f'<div id="info-body"></div></div><script>{script}</script></body></html>')


# CLEAR_REVIEW_VIEW_V1
def _cv_reset_review_view(owner_id):
    prefixes = (
        "review_stacked_count_charts_", "review_weight_standard_distribution_", "review_heatmap_",
        "review_prize_over_time_", "review_condition_timeline_", "review_matrix_",
        "review_jockey_venue_", "review_results_table_", "review_jockey_place_chart_", "review_trainer_place_chart_", "review_stallion_place_chart_", "review_horse_birthday_timeline_",
    )
    defaults = {
        "review_matrix_mode_": "Top-3 rate", "review_jockey_venue_mode_": "Top-3 rate",
        "review_heatmap_venue_minimum_": 3, "review_matrix_minimum_": 1,
        "review_jockey_venue_cell_minimum_": 1, "review_jockey_venue_jockey_minimum_": 3,
        "review_jockey_venue_jockey_limit_": 20, "review_jockey_place_chart_minimum_": 3, "review_jockey_place_chart_limit_": 15, "review_trainer_place_chart_minimum_": 3, "review_trainer_place_chart_limit_": 15, "review_stallion_place_chart_minimum_": 3, "review_stallion_place_chart_limit_": 15, "review_horse_birthday_timeline_minimum_": 2, "review_horse_birthday_timeline_limit_": 20,
    }
    suffix = f"_{owner_id}"
    for key in list(st.session_state.keys()):
        if not (isinstance(key, str) and key.startswith(prefixes) and key.endswith(suffix)):
            continue
        stem = key[:len(key) - len(str(owner_id))]
        current = st.session_state.get(key)
        if stem in defaults:
            st.session_state[key] = defaults[stem]
        elif isinstance(current, bool):
            st.session_state[key] = False
        else:
            st.session_state.pop(key, None)

# HORSE_BIRTHDAY_TIMELINE_V2
def _hb_render(owner_id, first, second=None, second_enabled=False):
    if not st.checkbox("Show horse birthday timeline by jockey", value=False, key=f"review_horse_birthday_timeline_visible_{owner_id}"):
        return
    from datetime import date
    from html import escape
    import streamlit.components.v1 as components
    use_second = False
    if second_enabled:
        use_second = st.checkbox("Use second-filter results for the horse birthday timeline", value=False,
                                 key=f"review_horse_birthday_timeline_second_{owner_id}")
    records = second if use_second and second is not None else first
    minimum_col, limit_col = st.columns(2)
    with minimum_col:
        minimum = int(st.number_input("Minimum horses per jockey", min_value=1, max_value=1000, value=2, step=1,
                                      key=f"review_horse_birthday_timeline_minimum_{owner_id}"))
    with limit_col:
        limit = int(st.number_input("Maximum jockeys shown", min_value=1, max_value=100, value=20, step=1,
                                    key=f"review_horse_birthday_timeline_limit_{owner_id}"))
    birthdays = _bd_birthday_map_cached(owner_id)
    races, no_birthday, skipped = {}, set(), 0
    for entry in records:
        jockey = str(entry.get("jockey_name") or "").strip()
        horse_id = entry.get("horse_id")
        race_day = _ct_date(entry.get("date_of_race"))
        if not jockey or horse_id is None or race_day is None:
            skipped += 1
            continue
        birthday = birthdays.get(horse_id)
        if birthday is None:
            no_birthday.add(horse_id)
            continue
        races.setdefault(jockey, {}).setdefault(horse_id, []).append((race_day, birthday, entry))
    scope = "Second filter" if use_second else "First filter"
    eligible = [j for j, horses in races.items() if len(horses) >= minimum]
    jockeys = sorted(eligible, key=lambda j: (-len(races[j]), j.casefold()))[:limit]
    if not jockeys:
        st.info(f"No jockey has {minimum} or more horses with a registered birthday under these conditions.")
        return
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    base = date(2000, 1, 1)
    left, right, top, bottom = 130, 170, 14, 34
    width = 960
    plot = width - left - right

    def x_of(day):
        return left + plot * (date(2000, day.month, day.day) - base).days / 365

    groups, heights = {}, []
    for jockey in jockeys:
        stacks = {}
        for horse_id, items in races[jockey].items():
            birthday = items[0][1]
            stacks.setdefault((birthday.month, birthday.day), []).extend(
                (horse_id, race_day, birthday, entry) for race_day, birthday, entry in sorted(items, key=lambda item: item[0]))
        groups[jockey] = stacks
        heights.append(max(44, 14 + 9 * max((len(v) for v in stacks.values()), default=1)))
    height = top + bottom + sum(heights)
    parts = [f'<svg viewBox="0 0 {width} {height}" xmlns="http://www.w3.org/2000/svg" style="width:100%;height:auto;display:block" '
             f'role="img" aria-label="Horse birthdays by jockey, ignoring year">']
    for index, month in enumerate(months):
        start = (date(2000, index + 1, 1) - base).days
        end = (date(2000, index + 2, 1) - base).days if index < 11 else 366
        x1, x2 = left + plot * start / 365, left + plot * end / 365
        if index % 2 == 0:
            parts.append(f'<rect x="{x1:.1f}" y="{top}" width="{x2 - x1:.1f}" height="{height - top - bottom + 6}" fill="#1e293b" opacity="0.55"/>')
        parts.append(f'<text x="{(x1 + x2) / 2:.1f}" y="{height - 10}" text-anchor="middle" fill="#cbd5e1" font-size="11">{month}</text>')
    offset = top
    for row, jockey in enumerate(jockeys):
        band = heights[row]
        y_mid = offset + band / 2
        horses = races[jockey]
        counts = {}
        for items in horses.values():
            month = items[0][1].month
            counts[month] = counts.get(month, 0) + 1
        peak_month = min(counts, key=lambda m: (-counts[m], m))
        peak = f"{months[peak_month - 1]}: {counts[peak_month]}/{len(horses)} horses"
        name = jockey if len(jockey) <= 17 else jockey[:16] + "…"
        parts.append(f'<line x1="{left}" x2="{width - right}" y1="{y_mid:.1f}" y2="{y_mid:.1f}" stroke="#334155" stroke-width="1"/>')
        parts.append(f'<text x="{left - 8}" y="{y_mid + 4:.1f}" text-anchor="end" fill="#f8fafc" font-size="12"><title>{escape(jockey)}</title>{escape(name)}</text>')
        parts.append(f'<text x="{width - right + 10}" y="{y_mid + 4:.1f}" fill="#cbd5e1" font-size="11">{escape(peak)}</text>')
        for (month, day_of_month), stack in groups[jockey].items():
            count = len(stack)
            step = min(9, (band - 14) / max(count, 1))
            for index, (horse_id, race_day, birthday, entry) in enumerate(stack):
                x = x_of(birthday)
                y = y_mid + (index - (count - 1) / 2) * step
                place_text = str(entry.get("finished_place") or "").strip()
                place = int(place_text) if place_text.isdecimal() else None
                colour = "#34d399" if place is not None and place <= 3 else ("#94a3b8" if place is not None else "none")
                stroke = "#f8fafc" if place is None else "#0f172a"
                horse = str(entry.get("horse_name") or "").strip() or f"Horse #{horse_id}"
                prize = entry.get("prize")
                distance = entry.get("distance")
                days = (race_day - birthday).days
                pairs = [
                    ("Horse", horse), ("Race date", race_day.isoformat()),
                    ("Race", str(entry.get("race_name") or "").strip()),
                    ("Place", place_text if place_text else "No finished place recorded"),
                    ("Prize", f"¥{prize:,.0f}" if isinstance(prize, (int, float)) and not isinstance(prize, bool) and prize > 0 else ""),
                    ("Venue", str(entry.get("venue_name") or "").strip()),
                    ("Distance", f"{int(distance)} m" if isinstance(distance, (int, float)) and distance > 0 else ""),
                    ("Birthday", birthday.isoformat()),
                    ("Days from birthday", f"{days:,} days ({days / 365.25:.1f} years)"),
                    ("Jockey", jockey),
                ]
                label = f"{horse} | {race_day.isoformat()} | place {place_text or '-'} | born {birthday.isoformat()}"
                parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.5" fill="{colour}" stroke="{stroke}" stroke-width="1.2"><title>{escape(label)}</title></circle>')
                parts.append(f'<circle class="hit" cx="{x:.1f}" cy="{y:.1f}" r="9" fill="transparent" data-info="{_ct_info_attr(pairs)}"></circle>')
        offset += band
    parts.append("</svg>")
    legend = ('<div style="display:flex;gap:16px;flex-wrap:wrap;font-size:12px;color:#cbd5e1;margin:6px 0 2px">'
              '<span><span style="color:#34d399">&#9679;</span> top 3 finish</span>'
              '<span><span style="color:#94a3b8">&#9679;</span> 4th or lower</span>'
              '<span><span style="color:#f8fafc">&#9675;</span> no finished place recorded</span>'
              '<span>One dot per race, placed by the horse&#39;s birth month and day (year ignored). Tap a dot for details.</span></div>')
    html = _ct_touch_page("Horse birthdays by jockey (month and day only)", legend, "".join(parts))
    notes = []
    if len(eligible) > len(jockeys):
        notes.append(f"{len(eligible) - len(jockeys)} more jockey(s) not shown (limit {limit}).")
    if no_birthday:
        notes.append(f"{len(no_birthday)} horse(s) without a registered birthday are not drawn.")
    if skipped:
        notes.append(f"{skipped} record(s) without a jockey, horse or race date are skipped.")
    st.caption(f"{scope}: rows are jockeys; each dot is one race, placed by the horse's birth month and day (year ignored), so a "
               "jockey whose horses share a birth season shows a cluster. Dots of the same horse stack vertically. " + " ".join(notes))
    components.html(html, height=int(max(height + 90, 300)), scrolling=False)


# WEIGHT_LIVE_V1
def _uw_live_weights(owner_id, entry):
    from contextlib import closing
    keys = _pw_editor_keys(owner_id, entry["id"])
    if keys["weight"] not in st.session_state:
        st.session_state[keys["weight"]] = float(entry.get("horse_weight") or 0.0)
    if keys["change"] not in st.session_state:
        st.session_state[keys["change"]] = float(entry.get("weight_change") or 0.0)
    if keys["previous"] not in st.session_state:
        _pw_ensure_column()
        with closing(get_db_connection()) as conn:
            row = conn.execute("SELECT previous_horse_weight FROM checklists WHERE id = ? AND owner_id = ?",
                               (entry["id"], owner_id)).fetchone()
        st.session_state[keys["previous"]] = float(row[0]) if row and row[0] else None
    args = (keys["weight"], keys["previous"], keys["change"])
    first, second, third = st.columns(3)
    with first:
        weight = st.number_input("Horse Weight (kg)", min_value=0.0, max_value=999.9, step=0.1, key=keys["weight"],
                                 on_change=_pw_link, args=args + ("weight",))
    with second:
        previous = st.number_input("Previous Weight (kg) (optional)", min_value=0.0, max_value=999.9, value=None, step=0.1,
                                   key=keys["previous"], on_change=_pw_link, args=args + ("previous",))
    with third:
        change = st.number_input("Weight Change (kg) (optional)", min_value=-999.9, max_value=999.9, step=0.1, key=keys["change"],
                                 on_change=_pw_link, args=args + ("change",),
                                 help="Negative for weight loss. Type a value and press Enter to recalculate the others.")
    st.caption("Press Enter after typing a weight: the missing one of Horse Weight, Previous Weight and Weight Change is "
               "calculated. If you type only Horse Weight, Previous Weight is set to the same value (unchanged).")
    return weight, previous, change


# JOCKEY_PLACE_COUNT_CHART_V1
def _jp_ordinal(number):
    if 10 <= number % 100 <= 20:
        return f"{number}th"
    return f"{number}" + {1: "st", 2: "nd", 3: "rd"}.get(number % 10, "th")


def _jp_colour(place):
    if place <= 10:
        return f"hsl({130 - 13 * (place - 1)}, 65%, 42%)"
    return f"hsl(220, 10%, {max(22, 58 - (place - 10) * 4)}%)"


def _jp_attr(pairs):
    import json
    from html import escape
    return escape(json.dumps([[a, b] for a, b in pairs], ensure_ascii=False), quote=True)


def _jp_stats(entries):
    from datetime import date

    def average(key):
        values = [e.get(key) for e in entries if isinstance(e.get(key), (int, float)) and not isinstance(e.get(key), bool)]
        return sum(values) / len(values) if values else None

    prize, weight, distance, interval = average("prize"), average("horse_weight"), average("distance"), average("interval_days")
    dates = [d for d in (_ct_date(e.get("date_of_race")) for e in entries) if d is not None]
    latest = max(dates, default=None)
    return [
        ("Avg prize", f"¥{prize:,.0f}" if prize is not None else "N/A"),
        ("Avg weight", f"{weight:,.1f} kg" if weight is not None else "N/A"),
        ("Avg distance", f"{distance:,.0f} m" if distance is not None else "N/A"),
        ("Avg days since last race", f"{interval:,.0f} days" if interval is not None else "N/A"),
        ("Last occurrence", f"{(date.today() - latest).days} days ago ({latest.isoformat()})" if latest else "N/A"),
    ]


def _jp_render(owner_id, first, second=None, second_enabled=False):
    if not st.checkbox("Show jockey place count stacked bar chart", value=False, key=f"review_jockey_place_chart_visible_{owner_id}"):
        return
    from html import escape
    import streamlit.components.v1 as components
    use_second = False
    if second_enabled:
        use_second = st.checkbox("Use second-filter results for the jockey place chart", value=False,
                                 key=f"review_jockey_place_chart_second_{owner_id}")
    records = second if use_second and second is not None else first
    minimum_col, limit_col, sort_col = st.columns(3)
    with minimum_col:
        minimum = int(st.number_input("Minimum races per jockey", min_value=1, max_value=1000, value=3, step=1,
                                      key=f"review_jockey_place_chart_minimum_{owner_id}"))
    with limit_col:
        limit = int(st.number_input("Maximum jockeys shown", min_value=1, max_value=100, value=15, step=1,
                                    key=f"review_jockey_place_chart_limit_{owner_id}"))
    with sort_col:
        order = st.selectbox("Sort jockeys by", ["Most races", "Most 1st places", "Highest top-3 rate"],
                             key=f"review_jockey_place_chart_sort_{owner_id}")
    percent = st.checkbox("Show each bar as a percentage of that jockey's races", value=False,
                          key=f"review_jockey_place_chart_percent_{owner_id}")
    counts, members, skipped = {}, {}, 0
    for entry in records:
        jockey = str(entry.get("jockey_name") or "").strip()
        place = str(entry.get("finished_place") or "").strip()
        if not jockey or not place.isdecimal() or int(place) < 1:
            skipped += 1
            continue
        row = counts.setdefault(jockey, {})
        row[int(place)] = row.get(int(place), 0) + 1
        members.setdefault((jockey, int(place)), []).append(entry)
    scope = "Second filter" if use_second else "First filter"
    totals = {j: sum(row.values()) for j, row in counts.items()}
    eligible = [j for j in counts if totals[j] >= minimum]
    keys = {"Most races": lambda j: (-totals[j], j.casefold()),
            "Most 1st places": lambda j: (-counts[j].get(1, 0), -totals[j], j.casefold()),
            "Highest top-3 rate": lambda j: (-sum(counts[j].get(p, 0) for p in (1, 2, 3)) / totals[j], -totals[j], j.casefold())}
    jockeys = sorted(eligible, key=keys[order])[:limit]
    if not jockeys:
        st.info(f"No jockey has {minimum} or more finished races under these conditions.")
        return
    places = sorted({p for j in jockeys for p in counts[j]})
    left, right, top, row_height, bar_height = 150, 90, 44, 34, 24
    width = 960
    height = top + row_height * len(jockeys) + 28
    plot = width - left - right
    scale = plot / max(totals[j] for j in jockeys) if not percent else None
    parts = [f'<svg viewBox="0 0 {width} {height}" xmlns="http://www.w3.org/2000/svg" style="width:100%;height:auto;display:block" '
             f'role="img" aria-label="Jockey place counts"><rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="8" '
             'fill="#f8fafc" stroke="#cbd5e1"/>']
    x = left
    for place in places:
        label = _jp_ordinal(place)
        parts.append(f'<rect x="{x}" y="12" width="12" height="12" rx="2" fill="{_jp_colour(place)}"/>'
                     f'<text x="{x + 16}" y="22" font-size="11" fill="#0f172a">{label}</text>')
        x += 16 + 7 * len(label) + 14
    for row, jockey in enumerate(jockeys):
        y = top + row * row_height
        total = totals[jockey]
        name = jockey if len(jockey) <= 19 else jockey[:18] + "…"
        parts.append(f'<text x="{left - 8}" y="{y + bar_height / 2 + 4}" text-anchor="end" font-size="12" fill="#0f172a">'
                     f'<title>{escape(jockey)}</title>{escape(name)}</text>')
        cursor = left
        for place in places:
            count = counts[jockey].get(place, 0)
            if not count:
                continue
            seg = plot * count / total if percent else count * scale
            share = count / total
            info = _jp_attr([("Jockey", jockey), ("Place", _jp_ordinal(place)), ("Count", f"{count} of {total} races"),
                              ("Share of this jockey's races", f"{share:.1%}")]
                             + _jp_stats(members[(jockey, place)]))
            parts.append(f'<rect class="cell" x="{cursor:.1f}" y="{y}" width="{max(seg, 0.5):.1f}" height="{bar_height}" '
                         f'fill="{_jp_colour(place)}" stroke="#ffffff" stroke-width="1" data-info="{info}">'
                         f'<title>{escape(jockey)}: {_jp_ordinal(place)} place x {count}</title></rect>')
            if seg >= 20:
                parts.append(f'<text x="{cursor + seg / 2:.1f}" y="{y + bar_height / 2 + 4}" text-anchor="middle" font-size="11" '
                             f'fill="#ffffff" pointer-events="none">{count}</text>')
            cursor += seg
        parts.append(f'<text x="{width - right + 8}" y="{y + bar_height / 2 + 4}" font-size="11" fill="#475569">{total} races</text>')
    parts.append("</svg>")
    page = _hmt_page("".join(parts)).replace("</style>", ".cell.sel{stroke:#f59e0b;stroke-width:3px}</style>", 1)
    notes = []
    if len(eligible) > len(jockeys):
        notes.append(f"{len(eligible) - len(jockeys)} more jockey(s) not shown (limit {limit}).")
    if skipped:
        notes.append(f"{skipped} record(s) without a jockey or a finished place number are not counted.")
    st.caption(f"{scope}: one bar per jockey, one colored segment per finishing place (every place is shown separately, nothing is "
               "grouped). " + ("Bars are scaled to each jockey's own races. " if percent else "Bar length is the number of races. ")
               + "Hover or tap a segment for its count and share. " + " ".join(notes))
    components.html(page, height=int(max(340, height + 30)), scrolling=False)

# TRAINER_STALLION_PLACE_COUNT_CHART_V1
def _pc_render(owner_id, first, second=None, second_enabled=False, kind="trainer"):
    noun, plural = kind, kind + "s"
    key_base = f"review_{kind}_place_chart"
    if not st.checkbox(f"Show {noun} place count stacked bar chart", value=False, key=f"{key_base}_visible_{owner_id}"):
        return
    from html import escape
    import streamlit.components.v1 as components
    use_second = False
    if second_enabled:
        use_second = st.checkbox(f"Use second-filter results for the {noun} place chart", value=False,
                                 key=f"{key_base}_second_{owner_id}")
    records = second if use_second and second is not None else first
    minimum_col, limit_col, sort_col = st.columns(3)
    with minimum_col:
        minimum = int(st.number_input(f"Minimum races per {noun}", min_value=1, max_value=1000, value=3, step=1,
                                      key=f"{key_base}_minimum_{owner_id}"))
    with limit_col:
        limit = int(st.number_input(f"Maximum {plural} shown", min_value=1, max_value=100, value=15, step=1,
                                    key=f"{key_base}_limit_{owner_id}"))
    with sort_col:
        order = st.selectbox(f"Sort {plural} by", ["Most races", "Most 1st places", "Highest top-3 rate"],
                             key=f"{key_base}_sort_{owner_id}")
    percent = st.checkbox(f"Show each bar as a percentage of that {noun}'s races", value=False,
                          key=f"{key_base}_percent_{owner_id}")
    counts, members, skipped = {}, {}, 0
    for entry in records:
        name_value = str(entry.get(f"{kind}_name") or "").strip()
        place = str(entry.get("finished_place") or "").strip()
        if not name_value or not place.isdecimal() or int(place) < 1:
            skipped += 1
            continue
        row = counts.setdefault(name_value, {})
        row[int(place)] = row.get(int(place), 0) + 1
        members.setdefault((name_value, int(place)), []).append(entry)
    scope = "Second filter" if use_second else "First filter"
    totals = {n: sum(row.values()) for n, row in counts.items()}
    eligible = [n for n in counts if totals[n] >= minimum]
    keys = {"Most races": lambda n: (-totals[n], n.casefold()),
            "Most 1st places": lambda n: (-counts[n].get(1, 0), -totals[n], n.casefold()),
            "Highest top-3 rate": lambda n: (-sum(counts[n].get(p, 0) for p in (1, 2, 3)) / totals[n], -totals[n], n.casefold())}
    shown = sorted(eligible, key=keys[order])[:limit]
    if not shown:
        st.info(f"No {noun} has {minimum} or more finished races under these conditions.")
        return
    places = sorted({p for n in shown for p in counts[n]})
    left, right, top, row_height, bar_height = 150, 90, 44, 34, 24
    width = 960
    height = top + row_height * len(shown) + 28
    plot = width - left - right
    scale = plot / max(totals[n] for n in shown) if not percent else None
    parts = [f'<svg viewBox="0 0 {width} {height}" xmlns="http://www.w3.org/2000/svg" style="width:100%;height:auto;display:block" '
             f'role="img" aria-label="{noun.title()} place counts"><rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="8" '
             'fill="#f8fafc" stroke="#cbd5e1"/>']
    x = left
    for place in places:
        label = _jp_ordinal(place)
        parts.append(f'<rect x="{x}" y="12" width="12" height="12" rx="2" fill="{_jp_colour(place)}"/>'
                     f'<text x="{x + 16}" y="22" font-size="11" fill="#0f172a">{label}</text>')
        x += 16 + 7 * len(label) + 14
    for row, name_value in enumerate(shown):
        y = top + row * row_height
        total = totals[name_value]
        short = name_value if len(name_value) <= 19 else name_value[:18] + "…"
        parts.append(f'<text x="{left - 8}" y="{y + bar_height / 2 + 4}" text-anchor="end" font-size="12" fill="#0f172a">'
                     f'<title>{escape(name_value)}</title>{escape(short)}</text>')
        cursor = left
        for place in places:
            count = counts[name_value].get(place, 0)
            if not count:
                continue
            seg = plot * count / total if percent else count * scale
            share = count / total
            info = _jp_attr([(noun.title(), name_value), ("Place", _jp_ordinal(place)), ("Count", f"{count} of {total} races"),
                              (f"Share of this {noun}'s races", f"{share:.1%}")]
                             + _jp_stats(members[(name_value, place)]))
            parts.append(f'<rect class="cell" x="{cursor:.1f}" y="{y}" width="{max(seg, 0.5):.1f}" height="{bar_height}" '
                         f'fill="{_jp_colour(place)}" stroke="#ffffff" stroke-width="1" data-info="{info}">'
                         f'<title>{escape(name_value)}: {_jp_ordinal(place)} place x {count}</title></rect>')
            if seg >= 20:
                parts.append(f'<text x="{cursor + seg / 2:.1f}" y="{y + bar_height / 2 + 4}" text-anchor="middle" font-size="11" '
                             f'fill="#ffffff" pointer-events="none">{count}</text>')
            cursor += seg
        parts.append(f'<text x="{width - right + 8}" y="{y + bar_height / 2 + 4}" font-size="11" fill="#475569">{total} races</text>')
    parts.append("</svg>")
    page = _hmt_page("".join(parts)).replace("</style>", ".cell.sel{stroke:#f59e0b;stroke-width:3px}</style>", 1)
    notes = []
    if len(eligible) > len(shown):
        notes.append(f"{len(eligible) - len(shown)} more {plural} not shown (limit {limit}).")
    if skipped:
        notes.append(f"{skipped} record(s) without a {noun} or a finished place number are not counted.")
    st.caption(f"{scope}: one bar per {noun}, one colored segment per finishing place (every place is shown separately, nothing is "
               "grouped). " + (f"Bars are scaled to each {noun}'s own races. " if percent else "Bar length is the number of races. ")
               + "Hover or tap a segment for its count and share. " + " ".join(notes))
    components.html(page, height=int(max(340, height + 30)), scrolling=False)


# SEQUENCE_BAR_RANGE_SLIDERS_V1
_RS_SPECS = {
    "odds": {"min": 0.0, "max": 100.0, "wide_max": 300.0, "step": 0.5, "format": "%.1f", "digits": 1, "low_default": 0.0, "high_default": 999.9},
    "weight": {"min": 350.0, "max": 600.0, "step": 1.0, "format": "%.0f", "digits": 1, "low_default": 0.0, "high_default": 999.9},
    "previous_weight": {"min": 350.0, "max": 600.0, "step": 1.0, "format": "%.0f", "digits": 1, "low_default": None, "high_default": None},
    "interval_days": {"min": 0, "scales": [(120, 1), (365, 1), (1000, 5)], "integer": True, "format": "%d",
                      "low_default": 0, "high_default": 9999, "caption": "days"},
    "birthday_days": {"min": 0, "scales": [(2000, 5), (3650, 10), (36500, 100)], "integer": True, "format": "%d",
                      "low_default": None, "high_default": None, "caption": "days"},
    "prize": {"min": 0.0, "scales": [(10000000.0, 10000.0), (100000000.0, 100000.0), (500000000.0, 500000.0),
                                     (2000000000.0, 2000000.0)], "format": "%.0f", "digits": 0,
              "low_default": 0.0, "high_default": 2000000000.0, "caption": "yen"},
}

_RS_CSS = """<style>
[class*="st-key-rs_wrap_"] { padding: 4px 18px 10px; }
[class*="st-key-rs_wrap_"] [role="slider"] {
    touch-action: none !important;
    -webkit-user-select: none; user-select: none;
    cursor: grab;
    box-shadow: 0 0 0 6px rgba(37, 99, 235, 0.28), 0 1px 4px rgba(0, 0, 0, 0.5) !important;
}
[class*="st-key-rs_wrap_"] [role="slider"]::after {
    content: ""; position: absolute; top: -18px; right: -18px; bottom: -18px; left: -18px;
}
[class*="st-key-rs_wrap_"] [data-baseweb="slider"] { touch-action: pan-y; padding-top: 6px; padding-bottom: 6px; }
@media (pointer: coarse) {
    [class*="st-key-rs_wrap_"] [role="slider"] { box-shadow: 0 0 0 9px rgba(37, 99, 235, 0.30), 0 1px 4px rgba(0, 0, 0, 0.5) !important; }
    [class*="st-key-rs_wrap_"] [role="slider"]::after { top: -26px; right: -26px; bottom: -26px; left: -26px; }
    [class*="st-key-rs_wrap_"] { padding: 10px 24px 16px; }
}
</style>"""


def _rs_cast(spec, value):
    return int(round(value)) if spec.get("integer") else float(value)


def _rs_scale_label(kind, value):
    if _RS_SPECS[kind].get("caption") == "yen":
        return f"¥{value / 1000000000:g}B" if value >= 1000000000 else f"¥{value / 1000000:g}M"
    return f"0–{value:,}"


def _rs_needed_max(spec, numbers):
    needed = spec["min"]
    low, high = numbers
    if low is not None and low > (spec["low_default"] if spec["low_default"] is not None else spec["min"]):
        needed = max(needed, float(low))
    if high is not None and (spec["high_default"] is None or high < spec["high_default"]):
        needed = max(needed, float(high))
    return needed


def _rs_position(spec, number, side):
    fallback = spec["min"] if side == "low" else spec["max"]
    if number is None:
        return _rs_cast(spec, fallback)
    try:
        return _rs_cast(spec, max(spec["min"], min(spec["max"], float(number))))
    except (TypeError, ValueError):
        return _rs_cast(spec, fallback)


def _rs_slider_changed(widget_key, base, from_key, to_key, kind, maximum):
    spec = _RS_SPECS[kind]
    new = st.session_state.get(widget_key)
    if not new or len(new) != 2:
        return
    low, high = float(new[0]), float(new[1])
    previous = st.session_state.get(base + "_prev") or (None, None)

    def number(value):
        return int(round(value)) if spec.get("integer") else round(value, spec.get("digits", 1))

    if low != previous[0]:
        st.session_state[from_key] = spec["low_default"] if low <= spec["min"] else number(low)
    if high != previous[1]:
        st.session_state[to_key] = spec["high_default"] if high >= maximum else number(high)
    st.session_state[base + "_numbers"] = (st.session_state.get(from_key), st.session_state.get(to_key))


def _rs_range_slider(owner_id, label, from_key, to_key, kind, disabled=False, exact_name=None):
    import re
    spec = dict(_RS_SPECS[kind])
    base = "rs_" + re.sub(r"[^0-9A-Za-z]+", "_", str(from_key))
    numbers = (st.session_state.get(from_key), st.session_state.get(to_key))
    changed = st.session_state.get(base + "_numbers") != numbers
    if changed:
        st.session_state[base + "_numbers"] = numbers
        st.session_state[base + "_version"] = st.session_state.get(base + "_version", 0) + 1
    exact = bool(exact_name) and bool(_bd_exact_checked(owner_id, exact_name))
    with st.container(key="rs_wrap_" + base[3:]):
        st.markdown(_RS_CSS, unsafe_allow_html=True)
        if spec.get("wide_max"):
            wide_key = base + "_wide"
            beyond = any(isinstance(v, (int, float)) and spec["max"] < v < 900 for v in numbers)
            if wide_key not in st.session_state or (changed and beyond):
                st.session_state[wide_key] = beyond
            if st.checkbox(f"Extend slider to {spec['wide_max']:g}", key=wide_key,
                           help=f"Off: the slider covers 0 to {spec['max']:g} for easier fine adjustment. "
                                f"On: it covers 0 to {spec['wide_max']:g}."):
                spec["max"] = spec["wide_max"]
        elif spec.get("scales"):
            scale_key = base + "_scale"
            maxima = [item[0] for item in spec["scales"]]
            needed = _rs_needed_max(spec, numbers)
            fitting = next((m for m in maxima if m >= needed), maxima[-1])
            current = st.session_state.get(scale_key)
            if current not in maxima or (changed and current < fitting):
                st.session_state[scale_key] = fitting
            chosen = st.radio("Slider scale", maxima, key=scale_key, horizontal=True,
                              format_func=lambda value: _rs_scale_label(kind, value),
                              help="A smaller scale makes small ranges easier to set by dragging.")
            spec["max"] = chosen
            spec["step"] = dict(spec["scales"])[chosen]
        low = min(_rs_position(spec, numbers[0], "low"), _rs_position(spec, numbers[1], "high"))
        high = _rs_position(spec, numbers[1], "high")
        widget_key = f"{base}_{st.session_state[base + '_version']}_{int(spec['max'])}"
        value = st.slider(label, min_value=spec["min"], max_value=spec["max"], value=(low, high), step=spec["step"],
                          format=spec["format"], key=widget_key, disabled=bool(disabled) or exact,
                          on_change=_rs_slider_changed, args=(widget_key, base, from_key, to_key, kind, spec["max"]),
                          help="Drag a handle to set the From and To boxes. Drag a handle fully to an end for no limit "
                               "on that side. Type exact values in the boxes above. Disabled while Exact is checked.")
        st.session_state[base + "_prev"] = (float(value[0]), float(value[1]))
        kind_caption = spec.get("caption")
        if kind_caption:
            prefix = "¥" if kind_caption == "yen" else ""
            unit = " days" if kind_caption == "days" else ""
            start = "no minimum" if value[0] <= spec["min"] else f"{prefix}{value[0]:,.0f}{unit}"
            end = "no maximum" if value[1] >= spec["max"] else f"{prefix}{value[1]:,.0f}{unit}"
            st.caption(f"Slider range: {start} to {end}")


def main():
    _review_was_logged_in = bool(st.session_state.get('logged_in', False))
    st.session_state.setdefault('app_navigation_page', 'Checklist Review')
    init_db()
    _br_migrate()
    _persistent_login_bootstrap()
    if not _review_was_logged_in and st.session_state.get('logged_in', False):
        st.session_state['app_navigation_page'] = 'Checklist Review'
    if 'logged_in' not in st.session_state:
        st.session_state.logged_in = False
    if not st.session_state.logged_in:
        render_login_page()
        return
    st.sidebar.title('Horse Checklist App')
    st.sidebar.write(f'Logged in as: {st.session_state.display_name}')
    page = _hcm_menu('Menu', _nt_menu_options(_ht_menu_options(_shin2_admin_options(['Checklist Review', 'Monthly Jockey Prize', 'Monthly Horse Owner Prize', 'Monthly Trainer Prize', 'Race Checklist', 'Account Settings', 'Horses', 'Horse Owners', 'Jockeys', 'Trainers', 'Breeding Farms', 'Breeding Regions', 'Stallions', 'Venues', 'Race Names', 'Criteria', 'Race Templates', 'Race Classes', 'Race Blog', 'Prize a Month — Stallions', 'Prize a Month — Breeding Farms', 'Prize a Month — Checklist Criteria']))), key='app_navigation_page')
    if st.sidebar.button('Logout'):
        _persistent_login_logout()
        st.rerun()
    if page == 'Notes':
        _nt_page()
        return
    if page == 'Horse Templates':
        _ht_page()
        return
    if page == _SHIN2_ADMIN_PAGE:
        _shin2_render_user_admin()
        return
    if page in {'Prize a Month — Stallions': 'stallion', 'Prize a Month — Breeding Farms': 'breedingfarm', 'Prize a Month — Checklist Criteria': 'criteria'}:
        _mpx_page({'Prize a Month — Stallions': 'stallion', 'Prize a Month — Breeding Farms': 'breedingfarm', 'Prize a Month — Checklist Criteria': 'criteria'}[page])
        return
    if page == 'Monthly Trainer Prize':
        _mc_page('trainer')
        return
    if page == 'Monthly Jockey Prize':
        _mc_page('jockey')
        return
    if page == 'Monthly Horse Owner Prize':
        _mc_page('owner')
        return
    if page == 'Race Templates':
        _rf_templates_page(st.session_state.user_id)
        return
    if page == 'Race Classes':
        _rf_classes_page(st.session_state.user_id)
        return
    if page == 'Race Blog':
        _rf_blog_page(st.session_state.user_id)
        return
    if page == 'Race Checklist':
        render_race_checklist_page()
    elif page == 'Checklist Review':
        render_checklist_review_page()
    elif page == 'Account Settings':
        render_account_settings_page()
    elif page == 'Horses':
        render_template_page('horse', 'Horses', 'Horse Name')
    elif page == 'Horse Owners':
        render_template_page('horse_owner', 'Horse Owners', 'Horse Owner Name')
    elif page == 'Jockeys':
        render_template_page('jockey', 'Jockeys', 'Jockey Name')
    elif page == 'Trainers':
        render_template_page('trainer', 'Trainers', 'Trainer Name')
    elif page == 'Breeding Farms':
        render_template_page('breeding_farm', 'Breeding Farms', 'Breeding Farm Name')
    elif page == 'Breeding Regions':
        render_template_page('breeding_region', 'Breeding Regions', 'Breeding Region Name (産地)')
    elif page == 'Stallions':
        render_template_page('stallion', 'Stallions', 'Stallion Name')
    elif page == 'Venues':
        render_template_page('venue', 'Venues', 'Venue Name')
    elif page == 'Race Names':
        render_template_page('race_name', 'Race Names', 'Race Name')
    elif page == 'Criteria':
        render_template_page('criteria', 'Criteria', 'Criteria Name')











st = _bd_template_streamlit(st)
_bd_template_flush()
if __name__ == "__main__":
    main()
_bd_template_flush(rerun=True)

# Optional weight-change filtering enabled.


# WEIGHT_CHART_EXPLICIT_PADDING_FIX_V1
