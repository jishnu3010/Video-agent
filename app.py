import os
import sys
import shutil
import time
from pathlib import Path
import streamlit as st

# Add parent directory to path to resolve imports if run from root
sys.path.append(str(Path(__file__).resolve().parent))

import config.settings as settings
from agents.orchestrator_agent import OrchestratorAgent

# ----------------------------------------------------
# STREAMLIT PAGE CONFIGURATION & INJECTED STYLES
# ----------------------------------------------------
st.set_page_config(
    page_title="AI Video Agent Studio",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="auto"
)

# Initialize theme mode state first so we can conditionally style the page
if "theme_mode" not in st.session_state:
    st.session_state.theme_mode = "Dark"

# Initialize sidebar expanded state
if "sidebar_expanded" not in st.session_state:
    if "sidebar" in st.query_params:
        st.session_state.sidebar_expanded = st.query_params["sidebar"] == "expanded"
    else:
        st.session_state.sidebar_expanded = True

# Same-origin iframe component to run parent-level JavaScript (syncs localStorage, detects tablet, sets tooltips)
import streamlit.components.v1 as components

tooltip_bg = "#0B0F19" if st.session_state.theme_mode == "Dark" else "#FFFFFF"
tooltip_border = "rgba(255, 255, 255, 0.1)" if st.session_state.theme_mode == "Dark" else "rgba(15, 23, 42, 0.1)"
tooltip_text = "#F8FAFC" if st.session_state.theme_mode == "Dark" else "#0F172A"
tooltip_shadow = "rgba(0, 0, 0, 0.5)" if st.session_state.theme_mode == "Dark" else "rgba(15, 23, 42, 0.08)"

js_sync_script = f"""
<script>
    (function() {{
        const parentWindow = window.parent;
        const parentDoc = parentWindow.document;
        
        // Sync URL query parameters and parent localStorage
        const urlParams = new URLSearchParams(parentWindow.location.search);
        const currentParam = urlParams.get("sidebar");
        const saved = parentWindow.localStorage.getItem("sidebar_expanded");
        const width = parentWindow.innerWidth;
        const isMobile = width < 768;
        const isTablet = width >= 768 && width <= 1024;
        
        let targetState = "expanded";
        if (isMobile) {{
            targetState = "expanded";
        }} else if (currentParam) {{
            targetState = currentParam;
            parentWindow.localStorage.setItem("sidebar_expanded", targetState === "expanded" ? "true" : "false");
        }} else if (saved !== null) {{
            targetState = saved === "true" ? "expanded" : "collapsed";
        }} else if (isTablet) {{
            targetState = "collapsed";
        }}
        
        if (currentParam !== targetState) {{
            urlParams.set("sidebar", targetState);
            // Bypass iframe sandbox top navigation restriction by executing in top window context
            const redirectScript = parentDoc.createElement("script");
            redirectScript.id = "sidebar-redirect-helper";
            redirectScript.text = `window.location.search = "${{urlParams.toString()}}";`;
            parentDoc.body.appendChild(redirectScript);
        }}

        // Setup parent window resize listener to collapse/expand dynamically when crossing breakpoints
        if (!parentWindow.sidebarResizeListenerAdded) {{
            parentWindow.sidebarResizeListenerAdded = true;
            let resizeTimeout;
            let lastIsTablet = isTablet;
            let lastIsMobile = isMobile;
            
            parentWindow.addEventListener("resize", () => {{
                clearTimeout(resizeTimeout);
                resizeTimeout = setTimeout(() => {{
                    const currentWidth = parentWindow.innerWidth;
                    const nowMobile = currentWidth < 768;
                    const nowTablet = currentWidth >= 768 && currentWidth <= 1024;
                    
                    if (lastIsTablet !== nowTablet || lastIsMobile !== nowMobile) {{
                        lastIsTablet = nowTablet;
                        lastIsMobile = nowMobile;
                        
                        const urlParamsInner = new URLSearchParams(parentWindow.location.search);
                        const target = nowMobile ? "expanded" : (nowTablet ? "collapsed" : "expanded");
                        urlParamsInner.set("sidebar", target);
                        
                        const redirectScript = parentDoc.createElement("script");
                        redirectScript.id = "sidebar-redirect-helper";
                        redirectScript.text = `window.location.search = "${{urlParamsInner.toString()}}";`;
                        parentDoc.body.appendChild(redirectScript);
                    }}
                }}, 200);
            }});
        }}

        // Setup a single global floating tooltip element in parent window context
        let tooltipDiv = parentDoc.getElementById("custom-sidebar-tooltip");
        if (!tooltipDiv) {{
            tooltipDiv = parentDoc.createElement("div");
            tooltipDiv.id = "custom-sidebar-tooltip";
            tooltipDiv.style.position = "fixed";
            tooltipDiv.style.background = "{tooltip_bg}";
            tooltipDiv.style.border = "1px solid {tooltip_border}";
            tooltipDiv.style.color = "{tooltip_text}";
            tooltipDiv.style.padding = "6px 12px";
            tooltipDiv.style.borderRadius = "6px";
            tooltipDiv.style.fontSize = "0.78rem";
            tooltipDiv.style.fontFamily = "'Plus Jakarta Sans', sans-serif";
            tooltipDiv.style.fontWeight = "500";
            tooltipDiv.style.whiteSpace = "nowrap";
            tooltipDiv.style.opacity = "0";
            tooltipDiv.style.visibility = "hidden";
            tooltipDiv.style.transition = "opacity 150ms ease-in-out, transform 150ms ease-in-out";
            tooltipDiv.style.transform = "translateY(-50%) scale(0.95)";
            tooltipDiv.style.boxShadow = "0 4px 12px {tooltip_shadow}";
            tooltipDiv.style.zIndex = "999999";
            tooltipDiv.style.pointerEvents = "none";
            parentDoc.body.appendChild(tooltipDiv);
        }} else {{
            // Keep theme dynamically synced on hot reload
            tooltipDiv.style.background = "{tooltip_bg}";
            tooltipDiv.style.border = "1px solid {tooltip_border}";
            tooltipDiv.style.color = "{tooltip_text}";
            tooltipDiv.style.boxShadow = "0 4px 12px {tooltip_shadow}";
        }}

        // Periodically verify and set custom tooltip attributes & ARIA labels on sidebar buttons
        function setupTooltips() {{
            const currentParams = new URLSearchParams(parentWindow.location.search);
            const isCollapsed = currentParams.get("sidebar") === "collapsed";
            const buttons = parentDoc.querySelectorAll('[data-testid="stSidebar"] button');
            
            buttons.forEach(btn => {{
                const text = (btn.innerText || "").trim();
                const tooltipMap = {{
                    "📊": "Dashboard",
                    "🚀": "Creator Studio",
                    "📚": "History",
                    "🎨": "Templates",
                    "📂": "Assets",
                    "💖": "Brand Kit",
                    "🔑": "API Keys",
                    "⚙️": "Settings",
                    "☀️": "Switch Theme Mode",
                    "🌙": "Switch Theme Mode",
                    "🧪": "Toggle Offline Mode",
                    "🔌": "Toggle Offline Mode",
                    "👑": "Upgrade to Pro Plan",
                    "☰": isCollapsed ? "Expand Sidebar" : "Collapse Sidebar"
                }};
                
                let label = null;
                for (const [em, val] of Object.entries(tooltipMap)) {{
                    if (text.includes(em)) {{
                        label = val;
                        break;
                    }}
                }}
                
                if (label) {{
                    // Set ARIA label for screen readers accessibility
                    btn.setAttribute("aria-label", label);
                    btn.removeAttribute("title");
                    
                    if (!btn.hasTooltipListener) {{
                        btn.hasTooltipListener = true;
                        
                        btn.addEventListener("mouseenter", () => {{
                            const innerParams = new URLSearchParams(parentWindow.location.search);
                            if (innerParams.get("sidebar") !== "collapsed") return;
                            
                            const rect = btn.getBoundingClientRect();
                            tooltipDiv.innerText = label;
                            tooltipDiv.style.left = (rect.right + 12) + "px";
                            tooltipDiv.style.top = (rect.top + rect.height / 2) + "px";
                            tooltipDiv.style.opacity = "1";
                            tooltipDiv.style.visibility = "visible";
                            tooltipDiv.style.transform = "translateY(-50%) scale(1)";
                        }});
                        
                        btn.addEventListener("mouseleave", () => {{
                            tooltipDiv.style.opacity = "0";
                            tooltipDiv.style.visibility = "hidden";
                            tooltipDiv.style.transform = "translateY(-50%) scale(0.95)";
                        }});
                    }}
                }}
            }});
        }}
        
        setupTooltips();
        if (!parentWindow.sidebarTooltipInterval) {{
            parentWindow.sidebarTooltipInterval = parentWindow.setInterval(setupTooltips, 500);
        }}
    }})();
</script>
"""
components.html(js_sync_script, height=0)

def toggle_sidebar():
    st.session_state.sidebar_expanded = not st.session_state.sidebar_expanded
    state_str = "expanded" if st.session_state.sidebar_expanded else "collapsed"
    st.query_params["sidebar"] = state_str

# Dynamic sidebar layout styling overrides
sidebar_width = "280px" if st.session_state.sidebar_expanded else "72px"

sidebar_layout_css = f"""
<style>
    @media (min-width: 768px) {{
        /* Adjust sidebar width dynamically */
        [data-testid="stSidebar"] {{
            width: {sidebar_width} !important;
            min-width: {sidebar_width} !important;
            max-width: {sidebar_width} !important;
            transition: width 300ms cubic-bezier(0.2, 0.8, 0.2, 1), min-width 300ms cubic-bezier(0.2, 0.8, 0.2, 1), max-width 300ms cubic-bezier(0.2, 0.8, 0.2, 1) !important;
        }}
        
        /* Force overflow visible on sidebar container and its inner wrappers so tooltips can float outside the collapsed width */
        [data-testid="stSidebar"], 
        [data-testid="stSidebar"] > div, 
        [data-testid="stSidebar"] [data-testid="stSidebarUserContent"],
        [data-testid="stSidebar"] [data-testid="stSidebarNav"] {{
            overflow: visible !important;
        }}
        
        /* Adjust main content position and width dynamically to clear the sidebar width precisely (no overlap, no layout jumping) */
        [data-testid="stMain"] {{
            margin-left: {sidebar_width} !important;
            width: calc(100vw - {sidebar_width}) !important;
            max-width: calc(100vw - {sidebar_width}) !important;
            transition: margin-left 300ms cubic-bezier(0.2, 0.8, 0.2, 1), width 300ms cubic-bezier(0.2, 0.8, 0.2, 1), max-width 300ms cubic-bezier(0.2, 0.8, 0.2, 1) !important;
        }}
        
        /* Full width utilization for Streamlit main content block (no empty gaps, custom padding) */
        [data-testid="stMainBlockContainer"] {{
            max-width: 100% !important;
            width: 100% !important;
            padding-left: 32px !important;
            padding-right: 32px !important;
            padding-top: 32px !important;
            padding-bottom: 32px !important;
            margin: 0 !important;
        }}
        
        /* Smooth transition for sidebar children */
        [data-testid="stSidebar"] > div {{
            transition: padding 300ms cubic-bezier(0.2, 0.8, 0.2, 1) !important;
        }}
        
        /* Hide the default Streamlit sidebar collapse button on desktop so it doesn't conflict with our custom toggle */
        [data-testid="stSidebarCollapseButton"] {{
            display: none !important;
        }}
    }}
    
    @media (max-width: 767px) {{
        /* Mobile padding override for block container */
        [data-testid="stMainBlockContainer"] {{
            max-width: 100% !important;
            width: 100% !important;
            padding-left: 24px !important;
            padding-right: 24px !important;
            padding-top: 24px !important;
            padding-bottom: 24px !important;
            margin: 0 !important;
        }}
    }}
    
    /* Responsive grid columns for cards on Tablet (min-width: 768px and max-width: 1024px) */
    @media (min-width: 768px) and (max-width: 1024px) {{
        [data-testid="stHorizontalBlock"]:has(div[data-testid="column"] div[style*="min-height"]) {{
            flex-wrap: wrap !important;
            gap: 20px !important;
        }}
        
        [data-testid="stHorizontalBlock"]:has(div[data-testid="column"] div[style*="min-height"]) > div[data-testid="column"] {{
            flex: 1 1 calc(50% - 20px) !important;
            min-width: calc(50% - 20px) !important;
            max-width: calc(50% - 20px) !important;
        }}
    }}
    
    /* Responsive grid columns for cards on Mobile (max-width: 767px) */
    @media (max-width: 767px) {{
        [data-testid="stHorizontalBlock"]:has(div[data-testid="column"] div[style*="min-height"]) {{
            flex-direction: column !important;
            gap: 24px !important;
        }}
        
        [data-testid="stHorizontalBlock"]:has(div[data-testid="column"] div[style*="min-height"]) > div[data-testid="column"] {{
            flex: 1 1 100% !important;
            min-width: 100% !important;
            max-width: 100% !important;
        }}
    }}
</style>
"""
st.markdown(sidebar_layout_css, unsafe_allow_html=True)

# Sidebar overflow style overrides
sidebar_overflow_css = """
<style>
    /* Ensure no vertical scrollbars are clipped in the sidebar scroll area */
    [data-testid="stSidebar"] {
        overflow: visible !important;
    }
</style>
"""
st.markdown(sidebar_overflow_css, unsafe_allow_html=True)

if not st.session_state.sidebar_expanded:
    collapsed_btn_css = """
    <style>
        /* Center button contents when collapsed, overriding theme rules to render perfect circular buttons */
        div[data-testid="stSidebar"] button[data-testid="stBaseButton-secondary"],
        div[data-testid="stSidebar"] button[data-testid="stBaseButton-primary"] {
            text-align: center !important;
            justify-content: center !important;
            align-items: center !important;
            padding: 0px !important;
            min-height: 44px !important;
            height: 44px !important;
            border-radius: 50% !important; /* Fully rounded/circular icons in collapsed mode */
            width: 44px !important;
            margin: 8px auto !important;
            display: flex !important;
        }
        /* Make sure the inner div centers as well */
        div[data-testid="stSidebar"] button[data-testid^="stBaseButton"] div {
            text-align: center !important;
            justify-content: center !important;
            display: flex !important;
            align-items: center !important;
            margin: 0 auto !important;
        }
        /* Make sure emojis look centered and large */
        div[data-testid="stSidebar"] button[data-testid^="stBaseButton"] span {
            font-size: 1.2rem !important;
            display: flex !important;
            justify-content: center !important;
            align-items: center !important;
        }
    </style>
    """
    st.markdown(collapsed_btn_css, unsafe_allow_html=True)

# Target the toggle button specifically to keep it borderless and transparent
toggle_btn_css = """
<style>
    div[data-testid="stSidebar"] div[data-testid="stHorizontalBlock"] button {
        background: transparent !important;
        border: none !important;
        color: #94A3B8 !important;
        font-size: 1.25rem !important;
        justify-content: center !important;
        align-items: center !important;
    }
</style>
"""
st.markdown(toggle_btn_css, unsafe_allow_html=True)

# Hide deploy and main menu but KEEP the sidebar collapse chevron toggle button visible!
# (Hiding the entire header hides the collapse chevron icon button, making it impossible to reopen the sidebar).
header_visibility_css = """
<style>
    div[data-testid="stAppDeployButton"] {
        display: none !important;
    }
    div[data-testid="stMainMenu"] {
        display: none !important;
    }
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header[data-testid="stHeader"] {
        background: transparent !important;
    }
</style>
"""
st.markdown(header_visibility_css, unsafe_allow_html=True)

if st.session_state.theme_mode == "Dark":
    # Dark Mode CSS
    theme_css = """
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@300;400;500;600;700;800&family=Space+Grotesk:wght@400;500;600;700&display=swap');
        
        /* Base font override */
        html, body, [class*="css"] {
            font-family: 'Plus Jakarta Sans', sans-serif !important;
            color: #F8FAFC !important;
        }
        
        .stApp {
            background-color: #05070F !important;
        }
        
        /* Headers & titles */
        h1, h2, h3, h4, h5, h6 {
            font-family: 'Space Grotesk', sans-serif !important;
            font-weight: 700 !important;
            color: #F8FAFC !important;
            letter-spacing: -0.5px !important;
        }
        
        /* Custom Card Panels */
        .studio-card {
            background: rgba(15, 23, 42, 0.45);
            backdrop-filter: blur(12px);
            -webkit-backdrop-filter: blur(12px);
            border: 1px solid rgba(255, 255, 255, 0.06);
            border-radius: 16px;
            padding: 24px;
            margin-bottom: 20px;
            box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.3);
        }
        
        /* Clean Sidebar */
        [data-testid="stSidebar"] {
            background-color: #0B0F19 !important;
            border-right: 1px solid rgba(255, 255, 255, 0.06) !important;
        }
        
        /* Sidebar navigation buttons */
        div[data-testid="stSidebar"] button[data-testid="stBaseButton-secondary"] {
            background: transparent !important;
            border: none !important;
            color: #94A3B8 !important;
            text-align: left !important;
            justify-content: flex-start !important;
            width: 100% !important;
            font-family: 'Plus Jakarta Sans', sans-serif !important;
            font-size: 0.95rem !important;
            padding: 10px 16px !important;
            border-radius: 8px !important;
            transition: all 0.2s ease !important;
        }
        
        div[data-testid="stSidebar"] button[data-testid="stBaseButton-secondary"]:hover {
            background: rgba(112, 0, 255, 0.1) !important;
            color: #00E5FF !important;
        }
        
        div[data-testid="stSidebar"] button[data-testid="stBaseButton-primary"] {
            background: linear-gradient(135deg, rgba(112, 0, 255, 0.2) 0%, rgba(0, 229, 255, 0.08) 100%) !important;
            border: 1px solid rgba(112, 0, 255, 0.35) !important;
            box-shadow: 0 4px 12px rgba(112, 0, 255, 0.15) !important;
            color: #FFFFFF !important;
            text-align: left !important;
            justify-content: flex-start !important;
            width: 100% !important;
            border-radius: 8px !important;
            font-family: 'Plus Jakarta Sans', sans-serif !important;
            font-size: 0.95rem !important;
            font-weight: 600 !important;
            padding: 10px 16px !important;
        }
        
        /* Main primary buttons (Next, Generate, etc.) */
        div.stButton > button[data-testid="stBaseButton-primary"]:not(div[data-testid="stSidebar"] button) {
            background: linear-gradient(135deg, #7000FF 0%, #6366F1 50%, #00E5FF 100%) !important;
            color: #FFFFFF !important;
            border: none !important;
            font-weight: 600 !important;
            border-radius: 10px !important;
            padding: 10px 24px !important;
            font-size: 0.95rem !important;
            box-shadow: 0 4px 15px rgba(112, 0, 255, 0.25) !important;
            transition: all 0.2s ease-in-out !important;
        }
        
        div.stButton > button[data-testid="stBaseButton-primary"]:not(div[data-testid="stSidebar"] button):hover {
            transform: translateY(-2px) !important;
            box-shadow: 0 8px 25px rgba(0, 229, 255, 0.4) !important;
        }
        
        /* Main secondary buttons (Back, Cancel, etc.) */
        div.stButton > button[data-testid="stBaseButton-secondary"]:not(div[data-testid="stSidebar"] button) {
            background: rgba(15, 23, 42, 0.5) !important;
            border: 1px solid rgba(255, 255, 255, 0.1) !important;
            color: #E2E8F0 !important;
            font-weight: 500 !important;
            border-radius: 10px !important;
            padding: 10px 24px !important;
            transition: all 0.2s ease-in-out !important;
        }
        
        div.stButton > button[data-testid="stBaseButton-secondary"]:not(div[data-testid="stSidebar"] button):hover {
            border-color: #7000FF !important;
            color: #FFFFFF !important;
            background: rgba(112, 0, 255, 0.05) !important;
        }
        
        /* Input Fields overrides */
        div[data-testid="stTextInput"] input, div[data-testid="stTextArea"] textarea {
            background-color: rgba(15, 23, 42, 0.6) !important;
            border: 1px solid rgba(255, 255, 255, 0.08) !important;
            color: #F8FAFC !important;
            border-radius: 10px !important;
            padding: 12px !important;
        }
        
        div[data-testid="stTextInput"] input:focus, div[data-testid="stTextArea"] textarea:focus {
            border-color: #7000FF !important;
            box-shadow: 0 0 0 2px rgba(112, 0, 255, 0.2) !important;
        }
        
        /* Selectbox */
        div[data-testid="stSelectbox"] > div > div {
            background-color: rgba(15, 23, 42, 0.6) !important;
            border: 1px solid rgba(255, 255, 255, 0.08) !important;
            border-radius: 10px !important;
        }
        
        /* Slider Track */
        div[data-testid="stSlider"] [data-testid="stSliderTrack"] {
            background: rgba(255, 255, 255, 0.08) !important;
        }
        div[data-testid="stSlider"] [data-testid="stSliderTrack"] > div {
            background: linear-gradient(90deg, #7000FF 0%, #00E5FF 100%) !important;
        }
        div[data-testid="stSlider"] [data-testid="stSliderThumb"] {
            background-color: #FFFFFF !important;
            border: 2px solid #7000FF !important;
        }
        
        /* Progress bar */
        div[data-testid="stProgress"] div[role="progressbar"] > div {
            background: linear-gradient(90deg, #7000FF 0%, #00E5FF 100%) !important;
        }
        
        /* Live Logs Console */
        .terminal-log-container {
            background-color: #020617;
            border: 1px solid rgba(255, 255, 255, 0.08);
            border-radius: 10px;
            padding: 16px;
            font-family: 'Courier New', Courier, monospace;
            color: #38BDF8;
            max-height: 250px;
            overflow-y: auto;
            white-space: pre-wrap;
            margin-top: 10px;
            box-shadow: inset 0 2px 8px rgba(0, 0, 0, 0.8);
        }
        
        /* Keyboard outline accessibility highlights */
        input:focus-visible, textarea:focus-visible, select:focus-visible, button:focus-visible {
            outline: 2px solid #7000FF !important;
            outline-offset: 2px !important;
        }
        
        /* Skeleton loaders pulse animation */
        @keyframes pulse {
            0%, 100% { opacity: 1; }
            50% { opacity: .4; }
        }
        .skeleton-shape {
            animation: pulse 1.5s cubic-bezier(0.4, 0, 0.6, 1) infinite;
            background-color: rgba(255, 255, 255, 0.04);
            border-radius: 12px;
            border: 1px solid rgba(255, 255, 255, 0.02);
        }
        
        /* Scrollbar */
        ::-webkit-scrollbar {
            width: 8px;
            height: 8px;
        }
        ::-webkit-scrollbar-track {
            background: rgba(15, 23, 42, 0.1);
        }
        ::-webkit-scrollbar-thumb {
            background: rgba(255, 255, 255, 0.1);
            border-radius: 4px;
        }
        ::-webkit-scrollbar-thumb:hover {
            background: rgba(112, 0, 255, 0.4);
        }
        
        /* Responsive tweaks */
        @media (max-width: 768px) {
            .stApp {
                padding: 10px !important;
            }
            .studio-card {
                padding: 16px !important;
                margin-bottom: 12px !important;
            }
            div[data-testid="stHorizontalBlock"] {
                flex-direction: column !important;
            }
        }
    </style>
    """
    st.markdown(theme_css, unsafe_allow_html=True)
else:
    # Light Mode CSS
    theme_css = """
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@300;400;500;600;700;800&family=Space+Grotesk:wght@400;500;600;700&display=swap');
        
        /* Base font override */
        html, body, [class*="css"] {
            font-family: 'Plus Jakarta Sans', sans-serif !important;
            color: #0F172A !important;
        }
        
        .stApp {
            background-color: #F8FAFC !important;
        }
        
        /* Headers & titles */
        h1, h2, h3, h4, h5, h6 {
            font-family: 'Space Grotesk', sans-serif !important;
            font-weight: 700 !important;
            color: #0F172A !important;
            letter-spacing: -0.5px !important;
        }
        
        /* Custom Card Panels */
        .studio-card {
            background: rgba(255, 255, 255, 0.85) !important;
            backdrop-filter: blur(12px);
            -webkit-backdrop-filter: blur(12px);
            border: 1px solid rgba(15, 23, 42, 0.08) !important;
            border-radius: 16px;
            padding: 24px;
            margin-bottom: 20px;
            box-shadow: 0 8px 32px 0 rgba(15, 23, 42, 0.05) !important;
        }
        
        /* Clean Sidebar */
        [data-testid="stSidebar"] {
            background-color: #FFFFFF !important;
            border-right: 1px solid rgba(15, 23, 42, 0.08) !important;
        }
        
        /* Sidebar navigation buttons */
        div[data-testid="stSidebar"] button[data-testid="stBaseButton-secondary"] {
            background: transparent !important;
            border: none !important;
            color: #475569 !important;
            text-align: left !important;
            justify-content: flex-start !important;
            width: 100% !important;
            font-family: 'Plus Jakarta Sans', sans-serif !important;
            font-size: 0.95rem !important;
            padding: 10px 16px !important;
            border-radius: 8px !important;
            transition: all 0.2s ease !important;
        }
        
        div[data-testid="stSidebar"] button[data-testid="stBaseButton-secondary"]:hover {
            background: rgba(112, 0, 255, 0.05) !important;
            color: #7000FF !important;
        }
        
        div[data-testid="stSidebar"] button[data-testid="stBaseButton-primary"] {
            background: linear-gradient(135deg, rgba(112, 0, 255, 0.15) 0%, rgba(0, 229, 255, 0.08) 100%) !important;
            border: 1px solid rgba(112, 0, 255, 0.4) !important;
            box-shadow: 0 4px 12px rgba(112, 0, 255, 0.15) !important;
            color: #7000FF !important;
            text-align: left !important;
            justify-content: flex-start !important;
            width: 100% !important;
            border-radius: 8px !important;
            font-family: 'Plus Jakarta Sans', sans-serif !important;
            font-size: 0.95rem !important;
            font-weight: 600 !important;
            padding: 10px 16px !important;
        }
        
        /* Main primary buttons (Next, Generate, etc.) */
        div.stButton > button[data-testid="stBaseButton-primary"]:not(div[data-testid="stSidebar"] button) {
            background: linear-gradient(135deg, #7000FF 0%, #6366F1 50%, #00E5FF 100%) !important;
            color: #FFFFFF !important;
            border: none !important;
            font-weight: 600 !important;
            border-radius: 10px !important;
            padding: 10px 24px !important;
            font-size: 0.95rem !important;
            box-shadow: 0 4px 15px rgba(112, 0, 255, 0.25) !important;
            transition: all 0.2s ease-in-out !important;
        }
        
        div.stButton > button[data-testid="stBaseButton-primary"]:not(div[data-testid="stSidebar"] button):hover {
            transform: translateY(-2px) !important;
            box-shadow: 0 8px 25px rgba(0, 229, 255, 0.4) !important;
        }
        
        /* Main secondary buttons (Back, Cancel, etc.) */
        div.stButton > button[data-testid="stBaseButton-secondary"]:not(div[data-testid="stSidebar"] button) {
            background: rgba(255, 255, 255, 0.8) !important;
            border: 1px solid rgba(15, 23, 42, 0.12) !important;
            color: #1E293B !important;
            font-weight: 500 !important;
            border-radius: 10px !important;
            padding: 10px 24px !important;
            transition: all 0.2s ease-in-out !important;
        }
        
        div.stButton > button[data-testid="stBaseButton-secondary"]:not(div[data-testid="stSidebar"] button):hover {
            border-color: #7000FF !important;
            color: #7000FF !important;
            background: rgba(112, 0, 255, 0.05) !important;
        }
        
        /* Input Fields overrides */
        div[data-testid="stTextInput"] input, div[data-testid="stTextArea"] textarea {
            background-color: #FFFFFF !important;
            border: 1px solid rgba(15, 23, 42, 0.15) !important;
            color: #0F172A !important;
            border-radius: 10px !important;
            padding: 12px !important;
        }
        
        div[data-testid="stTextInput"] input:focus, div[data-testid="stTextArea"] textarea:focus {
            border-color: #7000FF !important;
            box-shadow: 0 0 0 2px rgba(112, 0, 255, 0.2) !important;
        }
        
        /* Selectbox */
        div[data-testid="stSelectbox"] > div > div {
            background-color: #FFFFFF !important;
            border: 1px solid rgba(15, 23, 42, 0.15) !important;
            border-radius: 10px !important;
        }
        
        /* Slider Track */
        div[data-testid="stSlider"] [data-testid="stSliderTrack"] {
            background: rgba(15, 23, 42, 0.08) !important;
        }
        div[data-testid="stSlider"] [data-testid="stSliderTrack"] > div {
            background: linear-gradient(90deg, #7000FF 0%, #00E5FF 100%) !important;
        }
        div[data-testid="stSlider"] [data-testid="stSliderThumb"] {
            background-color: #FFFFFF !important;
            border: 2px solid #7000FF !important;
        }
        
        /* Progress bar */
        div[data-testid="stProgress"] div[role="progressbar"] > div {
            background: linear-gradient(90deg, #7000FF 0%, #00E5FF 100%) !important;
        }
        
        /* Live Logs Console */
        .terminal-log-container {
            background-color: #0F172A;
            border: 1px solid rgba(15, 23, 42, 0.15);
            border-radius: 10px;
            padding: 16px;
            font-family: 'Courier New', Courier, monospace;
            color: #38BDF8;
            max-height: 250px;
            overflow-y: auto;
            white-space: pre-wrap;
            margin-top: 10px;
            box-shadow: inset 0 2px 8px rgba(0, 0, 0, 0.1);
        }
        
        /* Keyboard outline accessibility highlights */
        input:focus-visible, textarea:focus-visible, select:focus-visible, button:focus-visible {
            outline: 2px solid #7000FF !important;
            outline-offset: 2px !important;
        }
        
        /* Skeleton loaders pulse animation */
        @keyframes pulse {
            0%, 100% { opacity: 1; }
            50% { opacity: .4; }
        }
        .skeleton-shape {
            animation: pulse 1.5s cubic-bezier(0.4, 0, 0.6, 1) infinite;
            background-color: rgba(15, 23, 42, 0.05);
            border-radius: 12px;
            border: 1px solid rgba(15, 23, 42, 0.04);
        }
        
        /* Scrollbar */
        ::-webkit-scrollbar {
            width: 8px;
            height: 8px;
        }
        ::-webkit-scrollbar-track {
            background: rgba(15, 23, 42, 0.05);
        }
        ::-webkit-scrollbar-thumb {
            background: rgba(15, 23, 42, 0.15);
            border-radius: 4px;
        }
        ::-webkit-scrollbar-thumb:hover {
            background: rgba(112, 0, 255, 0.4);
        }
        
        /* Responsive tweaks */
        @media (max-width: 768px) {
            .stApp {
                padding: 10px !important;
            }
            .studio-card {
                padding: 16px !important;
                margin-bottom: 12px !important;
            }
            div[data-testid="stHorizontalBlock"] {
                flex-direction: column !important;
            }
        }
    </style>
    """
    st.markdown(theme_css, unsafe_allow_html=True)

# ----------------------------------------------------
# STATE INITIALIZATION
# ----------------------------------------------------
if "current_page" not in st.session_state:
    st.session_state.current_page = "Dashboard"
if "wizard_step" not in st.session_state:
    st.session_state.wizard_step = 1

# Wizard states
if "creator_prompt" not in st.session_state:
    st.session_state.creator_prompt = ""
if "creator_mode" not in st.session_state:
    st.session_state.creator_mode = "standard"
if "creator_language" not in st.session_state:
    st.session_state.creator_language = "English"
if "creator_voice" not in st.session_state:
    st.session_state.creator_voice = "male" # Default voice selection Guy (male)
if "creator_voice_provider" not in st.session_state:
    st.session_state.creator_voice_provider = "edge"
if "creator_aspect_ratio" not in st.session_state:
    st.session_state.creator_aspect_ratio = "16:9"
if "creator_duration" not in st.session_state:
    st.session_state.creator_duration = 3
if "creator_quality" not in st.session_state:
    st.session_state.creator_quality = "1080p (Full HD)"
if "creator_subtitles" not in st.session_state:
    st.session_state.creator_subtitles = True
if "creator_subtitle_style" not in st.session_state:
    st.session_state.creator_subtitle_style = "Modern Bold"
if "creator_bg_music" not in st.session_state:
    st.session_state.creator_bg_music = True
if "creator_bg_music_theme" not in st.session_state:
    st.session_state.creator_bg_music_theme = "Ambient Inspire"
if "creator_music_volume" not in st.session_state:
    st.session_state.creator_music_volume = 20

# Run logs & orchestrator result cache
if "live_logs" not in st.session_state:
    st.session_state.live_logs = []
if "generation_progress" not in st.session_state:
    st.session_state.generation_progress = 0.0
if "current_status" not in st.session_state:
    st.session_state.current_status = ""
if "final_video_result" not in st.session_state:
    st.session_state.final_video_result = None

# Providers Selection
if "api_llm_provider" not in st.session_state:
    st.session_state.api_llm_provider = settings.DEFAULT_LLM_PROVIDER
if "api_image_provider" not in st.session_state:
    st.session_state.api_image_provider = settings.DEFAULT_IMAGE_PROVIDER
if "api_tts_provider" not in st.session_state:
    st.session_state.api_tts_provider = settings.DEFAULT_TTS_PROVIDER

# Initialize default assets in workspace
from utils.asset_generator import generate_default_assets
generate_default_assets(settings.ASSETS_DIR)

orchestrator = OrchestratorAgent()

# Helper to save updated keys to settings and .env
def save_api_credentials(gemini_key, openai_key, groq_key, elevenlabs_key, assemblyai_key):
    settings.update_keys(
        gemini_key=gemini_key,
        openai_key=openai_key,
        groq_key=groq_key,
        elevenlabs_key=elevenlabs_key,
        assemblyai_key=assemblyai_key
    )
    # Write directly to the .env file programmatically
    env_lines = [
        f"GEMINI_API_KEY={gemini_key}\n",
        f"OPENAI_API_KEY={openai_key}\n",
        f"GROQ_API_KEY={groq_key}\n",
        f"ELEVENLABS_API_KEY={elevenlabs_key}\n",
        f"ASSEMBLYAI_API_KEY={assemblyai_key}\n",
        f"DEFAULT_LLM_PROVIDER={st.session_state.api_llm_provider}\n",
        f"DEFAULT_IMAGE_PROVIDER={st.session_state.api_image_provider}\n",
        f"DEFAULT_TTS_PROVIDER={st.session_state.api_tts_provider}\n",
        f"DEFAULT_VOICE_NAME={settings.DEFAULT_VOICE_NAME}\n",
        f"CACHE_DIR=cache\n",
        f"OUTPUT_DIR=output\n",
        f"LOG_DIR=logs\n",
        f"ASSETS_DIR=assets\n"
    ]
    try:
        with open(".env", "w", encoding="utf-8") as f:
            f.writelines(env_lines)
    except Exception as e:
        print(f"Error saving to .env: {e}")

# Render the visual compilation pipeline nodes
def render_visual_pipeline(prog):
    stages = [
        {"key": "script", "title": "Scriptwriter Agent", "desc": "Compiles the screenplay structure", "start": 0.0, "end": 0.20},
        {"key": "voice", "title": "Voice Narrator Agent", "desc": "Synthesizes multilingual narrations", "start": 0.20, "end": 0.40},
        {"key": "visuals", "title": "Visual Illustrator Agent", "desc": "Renders vector sketches & cards", "start": 0.40, "end": 0.70},
        {"key": "subtitles", "title": "Subtitle Encoder Agent", "desc": "Generates synchronized subtitle tracks", "start": 0.70, "end": 0.80},
        {"key": "compiler", "title": "Assembly Compiler Agent", "desc": "Overlays elements, frames, & background tracks", "start": 0.80, "end": 0.95}
    ]
    
    html = '<div style="display: flex; flex-direction: column; gap: 10px; margin-top: 15px;">'
    for idx, stage in enumerate(stages):
        is_completed = prog >= stage["end"]
        is_active = stage["start"] <= prog < stage["end"]
        
        # Color coding
        if is_completed:
            bg_color = "rgba(16, 185, 129, 0.08)"
            border_color = "rgba(16, 185, 129, 0.3)"
            icon = "✅"
            icon_color = "#10B981"
            title_color = "#E2E8F0" if st.session_state.theme_mode == "Dark" else "#334155"
        elif is_active:
            bg_color = "rgba(112, 0, 255, 0.08)"
            border_color = "#7000FF"
            icon = "⏳"
            icon_color = "#00E5FF"
            title_color = "#FFFFFF" if st.session_state.theme_mode == "Dark" else "#0F172A"
        else:
            bg_color = "rgba(255, 255, 255, 0.02)" if st.session_state.theme_mode == "Dark" else "rgba(15, 23, 42, 0.02)"
            border_color = "rgba(255, 255, 255, 0.04)" if st.session_state.theme_mode == "Dark" else "rgba(15, 23, 42, 0.05)"
            icon = "⚪"
            icon_color = "#64748B"
            title_color = "#94A3B8" if st.session_state.theme_mode == "Dark" else "#64748B"
            
        html += f"""
        <div style="
            display: flex;
            align-items: center;
            gap: 14px;
            padding: 12px 16px;
            border-radius: 12px;
            background: {bg_color};
            border: 1px solid {border_color};
        ">
            <span style="font-size: 1.25rem; color: {icon_color};">{icon}</span>
            <div style="flex-grow: 1;">
                <div style="font-weight: 700; font-size: 0.88rem; color: {title_color};">{stage['title']}</div>
                <div style="font-size: 0.75rem; color: #94A3B8; margin-top: 1px;">{stage['desc']}</div>
            </div>
        </div>
        """
        if idx < len(stages) - 1:
            line_color = "#10B981" if is_completed else ("#7000FF" if is_active else "rgba(255,255,255,0.06)")
            html += f'<div style="width: 2px; height: 10px; background: {line_color}; margin-left: 28px;"></div>'
            
    html += '</div>'
    return html

# ----------------------------------------------------
# NAVIGATION SIDEBAR
# ----------------------------------------------------
with st.sidebar:
    if st.session_state.sidebar_expanded:
        title_col, toggle_col = st.columns([0.8, 0.2])
        with title_col:
            st.markdown("""
            <div style="display: flex; align-items: center; gap: 10px; margin-bottom: 24px; padding: 0 10px;">
                <span style="font-size: 2rem;">🎬</span>
                <span style="font-size: 1.4rem; font-weight: 800; font-family: 'Space Grotesk', sans-serif; background: linear-gradient(135deg, #00E5FF 0%, #7000FF 100%); -webkit-background-clip: text; -webkit-text-fill-color: transparent;">AI Video Agent</span>
            </div>
            """, unsafe_allow_html=True)
        with toggle_col:
            if st.button("☰", key="sidebar_toggle_expanded", help="Collapse Sidebar"):
                toggle_sidebar()
                st.rerun()
    else:
        st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)
        col_c, = st.columns(1)
        with col_c:
            if st.button("☰", key="sidebar_toggle_collapsed", help="Expand Sidebar"):
                toggle_sidebar()
                st.rerun()
        st.markdown("<div style='height: 20px;'></div>", unsafe_allow_html=True)
        
    # Sidebar navigation pages
    menu_items = {
        "Dashboard": "📊 Dashboard" if st.session_state.sidebar_expanded else "📊",
        "Creator Studio": "🚀 Creator Studio" if st.session_state.sidebar_expanded else "🚀",
        "History": "📚 History" if st.session_state.sidebar_expanded else "📚",
        "Templates": "🎨 Templates" if st.session_state.sidebar_expanded else "🎨",
        "Assets": "📂 Assets" if st.session_state.sidebar_expanded else "📂",
        "Brand Kit": "💖 Brand Kit" if st.session_state.sidebar_expanded else "💖",
        "API Keys": "🔑 API Keys" if st.session_state.sidebar_expanded else "🔑",
        "Settings": "⚙️ Settings" if st.session_state.sidebar_expanded else "⚙️"
    }
    
    for page_key, label in menu_items.items():
        is_active = st.session_state.current_page == page_key
        help_text = None if st.session_state.sidebar_expanded else page_key
        if st.button(label, key=f"nav_{page_key}", type="primary" if is_active else "secondary", use_container_width=True, help=help_text):
            st.session_state.current_page = page_key
            st.rerun()
            
    # Toggles section
    if st.session_state.sidebar_expanded:
        st.markdown("---")
        st.markdown("<p style='font-size:0.75rem; color:#64748B; font-weight:600; margin-bottom:10px; margin-top:-10px;'>CONFIGURATION & QUICK TOGGLES</p>", unsafe_allow_html=True)
        
        # 1. Theme toggle
        is_light_theme = st.session_state.theme_mode == "Light"
        theme_val = st.toggle("☀️ Light Theme Mode", value=is_light_theme)
        new_theme = "Light" if theme_val else "Dark"
        if new_theme != st.session_state.theme_mode:
            st.session_state.theme_mode = new_theme
            st.rerun()
            
        # 2. Mock mode toggle
        is_mock = st.session_state.api_llm_provider == "mock"
        mock_val = st.toggle("🧪 Offline Dry-Run (Mock)", value=is_mock)
        if mock_val != is_mock:
            if mock_val:
                st.session_state.api_llm_provider = "mock"
                st.session_state.api_image_provider = "local"
                st.session_state.api_tts_provider = "edge"
            else:
                st.session_state.api_llm_provider = "gemini"
                st.session_state.api_image_provider = "dalle"
                st.session_state.api_tts_provider = "edge"
            st.rerun()
            
        # Pro Plan Premium Card
        st.markdown("""
        <div style="
            background: linear-gradient(135deg, rgba(112, 0, 255, 0.15) 0%, rgba(0, 229, 255, 0.05) 100%);
            border: 1px solid rgba(112, 0, 255, 0.25);
            border-radius: 12px;
            padding: 16px;
            margin: 24px 8px 12px 8px;
        ">
            <div style="font-weight: 700; color: #FFFFFF; font-size: 0.95rem; display: flex; align-items: center; gap: 6px; margin-bottom: 4px;">👑 Pro Plan</div>
            <div style="color: #94A3B8; font-size: 0.78rem; margin-bottom: 12px;">Unlimited high-definition AI videos & custom styles.</div>
            <a href="#" style="
                background: linear-gradient(135deg, #7000FF 0%, #00E5FF 100%);
                color: #FFFFFF !important;
                text-decoration: none;
                padding: 8px 12px;
                border-radius: 8px;
                font-weight: 600;
                font-size: 0.8rem;
                display: block;
                text-align: center;
                box-shadow: 0 4px 12px rgba(112, 0, 255, 0.3);
            ">Upgrade Now</a>
        </div>
        """, unsafe_allow_html=True)
        
        # Offline Profile Box
        st.markdown(f"""
        <div style="
            display: flex;
            align-items: center;
            padding: 16px 10px;
            border-top: 1px solid rgba(255, 255, 255, 0.06);
            margin-top: 10px;
        ">
            <div style="
                width: 38px;
                height: 38px;
                border-radius: 50%;
                background: linear-gradient(135deg, #7000FF 0%, #00E5FF 100%);
                color: white;
                display: flex;
                align-items: center;
                justify-content: center;
                font-weight: 700;
                font-size: 0.9rem;
                margin-right: 12px;
                border: 2px solid rgba(255, 255, 255, 0.25);
            ">AC</div>
            <div>
                <div style="font-weight: 600; color: {'#FFFFFF' if st.session_state.theme_mode == 'Dark' else '#0F172A'}; font-size: 0.85rem; line-height: 1.2;">Alex Creator</div>
                <div style="color: #64748B; font-size: 0.72rem;">alex@work.com</div>
            </div>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown("---")
        # Collapsed: Show compact buttons for theme and mock
        is_light_theme = st.session_state.theme_mode == "Light"
        theme_icon = "☀️" if is_light_theme else "🌙"
        theme_tooltip = "Switch to Dark Mode" if is_light_theme else "Switch to Light Mode"
        if st.button(theme_icon, key="theme_toggle_collapsed", help=theme_tooltip, use_container_width=True):
            st.session_state.theme_mode = "Dark" if is_light_theme else "Light"
            st.rerun()
            
        is_mock = st.session_state.api_llm_provider == "mock"
        mock_icon = "🧪" if is_mock else "🔌"
        mock_tooltip = "Disable Mock Mode (Use Production APIs)" if is_mock else "Enable Offline Mock Mode"
        if st.button(mock_icon, key="mock_toggle_collapsed", help=mock_tooltip, use_container_width=True):
            if is_mock:
                st.session_state.api_llm_provider = "gemini"
                st.session_state.api_image_provider = "dalle"
                st.session_state.api_tts_provider = "edge"
            else:
                st.session_state.api_llm_provider = "mock"
                st.session_state.api_image_provider = "local"
                st.session_state.api_tts_provider = "edge"
            st.rerun()
            
        if st.button("👑", key="pro_plan_collapsed", help="👑 Upgrade to Pro Plan", use_container_width=True):
            st.toast("Upgrade to Pro Plan details link clicked!")
            
        # Collapsed Profile avatar AC only, centered
        st.markdown(f"""
        <div style="
            display: flex;
            justify-content: center;
            align-items: center;
            padding: 16px 0px;
            border-top: 1px solid rgba(255, 255, 255, 0.06);
            margin-top: 10px;
        " title="Alex Creator (alex@work.com)">
            <div style="
                width: 38px;
                height: 38px;
                border-radius: 50%;
                background: linear-gradient(135deg, #7000FF 0%, #00E5FF 100%);
                color: white;
                display: flex;
                align-items: center;
                justify-content: center;
                font-weight: 700;
                font-size: 0.9rem;
                border: 2px solid rgba(255, 255, 255, 0.25);
            ">AC</div>
        </div>
        """, unsafe_allow_html=True)

# ----------------------------------------------------
# MAIN CONTENT VIEWS
# ----------------------------------------------------

# PAGE 1: DASHBOARD
if st.session_state.current_page == "Dashboard":
    # Visual check theme text highlights
    hi_color = "#0F172A" if st.session_state.theme_mode == "Light" else "#94A3B8"
    st.markdown(f"<h4 style='color: {hi_color}; font-weight: 500; margin-bottom: 0px;'>Welcome back, Alex 👋</h4>", unsafe_allow_html=True)
    st.markdown("<h1 style='margin-top: 0px; margin-bottom: 24px;'>Dashboard</h1>", unsafe_allow_html=True)
    
    # Glowing glassmorphic call-to-action banner
    st.markdown("""
    <div style="
        background: linear-gradient(135deg, rgba(112, 0, 255, 0.2) 0%, rgba(0, 229, 255, 0.08) 100%);
        border: 1px solid rgba(255, 255, 255, 0.06);
        border-radius: 16px;
        padding: 32px;
        margin-bottom: 30px;
        position: relative;
        overflow: hidden;
    ">
        <div style="max-width: 60%; z-index: 2; position: relative;">
            <h1 style="font-size: 2.2rem; font-weight: 800; color: #FFFFFF; margin: 0; line-height: 1.25;">
                Turn Ideas Into <span style="background: linear-gradient(135deg, #00E5FF 0%, #7000FF 100%); -webkit-background-clip: text; -webkit-text-fill-color: transparent;">Stunning Videos</span> With AI
            </h1>
            <p style="color: #94A3B8; font-size: 0.95rem; margin-top: 12px; margin-bottom: 0px; line-height: 1.6;">
                Describe your educational topic, choose a visual layout template, and let our synchronized multi-agent pipeline compile, script, voice, and sync everything.
            </p>
        </div>
        <div style="position: absolute; right: 40px; bottom: -20px; font-size: 8rem; opacity: 0.15; user-select: none; z-index: 1;">
            🤖
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    # Render interactive button underneath/inside the banner area
    c_btn1, c_btn2 = st.columns([0.22, 0.78])
    with c_btn1:
        if st.button("✨ Create New Video", type="primary", use_container_width=True):
            st.session_state.current_page = "Creator Studio"
            st.session_state.wizard_step = 1
            st.rerun()
            
    st.markdown("### Choose a Video Mode")
    
    mode_col1, mode_col2, mode_col3 = st.columns(3, gap="medium")
    
    with mode_col1:
        st.markdown("""
        <div style="
            background: rgba(15, 23, 42, 0.4); 
            border: 1px solid rgba(255, 255, 255, 0.06); 
            border-radius: 12px; 
            padding: 24px; 
            min-height: 230px;
            transition: transform 0.3s ease;
        " onmouseover="this.style.transform='translateY(-5px)'" onmouseout="this.style.transform='translateY(0)'">
            <div style="display: flex; justify-content: space-between; align-items: center;">
                <span style="font-size: 2rem;">🎬</span>
                <span style="font-size: 0.72rem; background: rgba(0, 229, 255, 0.15); color: #00E5FF; padding: 2px 8px; border-radius: 12px; font-weight: 600;">⚡ est. ~15s</span>
            </div>
            <h3 style="margin: 10px 0 0 0; font-size: 1.15rem; color: #FFFFFF;">Standard AI Video</h3>
            <p style="color: #94A3B8; font-size: 0.82rem; margin-top: 8px; line-height: 1.5;">Beautiful AI typography slides, gradient cards, subtitles, and ambient soundtrack mixing.</p>
        </div>
        """, unsafe_allow_html=True)
        if st.button("Use Standard Mode", key="use_std", type="secondary", use_container_width=True):
            st.session_state.creator_mode = "standard"
            st.session_state.current_page = "Creator Studio"
            st.session_state.wizard_step = 2
            st.rerun()
            
    with mode_col2:
        st.markdown("""
        <div style="
            background: rgba(15, 23, 42, 0.4); 
            border: 1px solid rgba(255, 255, 255, 0.06); 
            border-radius: 12px; 
            padding: 24px; 
            min-height: 230px;
            transition: transform 0.3s ease;
        " onmouseover="this.style.transform='translateY(-5px)'" onmouseout="this.style.transform='translateY(0)'">
            <div style="display: flex; justify-content: space-between; align-items: center;">
                <span style="font-size: 2rem;">📝</span>
                <span style="font-size: 0.72rem; background: rgba(0, 229, 255, 0.15); color: #00E5FF; padding: 2px 8px; border-radius: 12px; font-weight: 600;">⚡ est. ~30s</span>
            </div>
            <h3 style="margin: 10px 0 0 0; font-size: 1.15rem; color: #FFFFFF;">Whiteboard Video</h3>
            <p style="color: #94A3B8; font-size: 0.82rem; margin-top: 8px; line-height: 1.5;">Simulates academic sketches with hand drawing brushes and sweeps erasers on note paper coordinates.</p>
        </div>
        """, unsafe_allow_html=True)
        if st.button("Use Whiteboard Mode", key="use_wb", type="secondary", use_container_width=True):
            st.session_state.creator_mode = "whiteboard"
            st.session_state.current_page = "Creator Studio"
            st.session_state.wizard_step = 2
            st.rerun()
            
    with mode_col3:
        st.markdown("""
        <div style="
            background: rgba(15, 23, 42, 0.4); 
            border: 1px solid rgba(255, 255, 255, 0.06); 
            border-radius: 12px; 
            padding: 24px; 
            min-height: 230px;
            transition: transform 0.3s ease;
        " onmouseover="this.style.transform='translateY(-5px)'" onmouseout="this.style.transform='translateY(0)'">
            <div style="display: flex; justify-content: space-between; align-items: center;">
                <span style="font-size: 2rem;">🎨</span>
                <span style="font-size: 0.72rem; background: rgba(0, 229, 255, 0.15); color: #00E5FF; padding: 2px 8px; border-radius: 12px; font-weight: 600;">⚡ est. ~45s</span>
            </div>
            <h3 style="margin: 10px 0 0 0; font-size: 1.15rem; color: #FFFFFF;">Animated Video</h3>
            <p style="color: #94A3B8; font-size: 0.82rem; margin-top: 8px; line-height: 1.5;">Draws flowchart process paths, circle clusters, and labeled structures with smooth camera pans.</p>
        </div>
        """, unsafe_allow_html=True)
        if st.button("Use Animated Mode", key="use_anim", type="secondary", use_container_width=True):
            st.session_state.creator_mode = "animated"
            st.session_state.current_page = "Creator Studio"
            st.session_state.wizard_step = 2
            st.rerun()

    st.markdown("<br>### Popular Templates", unsafe_allow_html=True)
    temp_col1, temp_col2, temp_col3 = st.columns(3, gap="medium")
    
    templates_list = [
        {"title": "Explain Photosynthesis", "desc": "Standard Mode | Biology 101", "prompt": "Explain photosynthesis to high schoolers, detailing light absorption, glucose synthesis, and oxygen release."},
        {"title": "How Databases Scale", "desc": "Whiteboard Mode | Tech Explainer", "prompt": "Detail how databases scale vertically and horizontally. Explain shards, replicas, write-ahead logs, and indexes."},
        {"title": "Neural Network Flows", "desc": "Animated Mode | Deep Learning", "prompt": "Draw a multi-layered neural network flow starting from input signals, passing through weighted nodes, and firing output classification values."}
    ]
    
    for idx, temp in enumerate(templates_list):
        with [temp_col1, temp_col2, temp_col3][idx]:
            st.markdown(f"""
            <div style="background: rgba(15, 23, 42, 0.3); border: 1px solid rgba(255, 255, 255, 0.05); border-radius: 10px; padding: 16px; min-height: 140px;">
                <h4 style="margin: 0; font-size: 0.95rem; color: #FFFFFF;">{temp['title']}</h4>
                <p style="color: #7000FF; font-size: 0.78rem; margin: 4px 0 10px 0; font-weight: 600;">{temp['desc']}</p>
                <p style="color: #94A3B8; font-size: 0.78rem; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; line-height: 1.4;">{temp['prompt']}</p>
            </div>
            """, unsafe_allow_html=True)
            if st.button("Use Template", key=f"use_temp_{idx}", type="secondary", use_container_width=True):
                st.session_state.creator_prompt = temp["prompt"]
                if "Standard" in temp["desc"]:
                    st.session_state.creator_mode = "standard"
                elif "Whiteboard" in temp["desc"]:
                    st.session_state.creator_mode = "whiteboard"
                else:
                    st.session_state.creator_mode = "animated"
                st.session_state.current_page = "Creator Studio"
                st.session_state.wizard_step = 1
                st.rerun()

# PAGE 2: CREATOR STUDIO
elif st.session_state.current_page == "Creator Studio":
    st.markdown("<h1 style='margin-bottom: 24px;'>Creator Studio</h1>", unsafe_allow_html=True)
    
    # ----------------------------------------------------
    # PROGRESS WIZARD INDICATOR BAR
    # ----------------------------------------------------
    step = st.session_state.wizard_step
    
    def get_step_styles(current_step, target_step):
        # Handle "ready" comparison
        curr_val = 6 if current_step == "ready" else int(current_step)
        targ_val = int(target_step)
        
        if curr_val == targ_val:
            return "background: #7000FF; color: #FFFFFF; border: 1px solid #7000FF;", "#FFFFFF" if st.session_state.theme_mode == "Dark" else "#0F172A", "font-weight: 700;"
        elif curr_val > targ_val:
            return "background: rgba(0, 229, 255, 0.2); color: #00E5FF; border: 1px solid #00E5FF;", "#94A3B8" if st.session_state.theme_mode == "Dark" else "#475569", "font-weight: 500;"
        else:
            return "background: rgba(255,255,255,0.04); color: #64748B; border: 1px solid rgba(255,255,255,0.08);", "#64748B", "font-weight: 400;"
            
    st1_bg, st1_tc, st1_fw = get_step_styles(step, 1)
    st2_bg, st2_tc, st2_fw = get_step_styles(step, 2)
    st3_bg, st3_tc, st3_fw = get_step_styles(step, 3)
    st4_bg, st4_tc, st4_fw = get_step_styles(step, 4)
    st5_bg, st5_tc, st5_fw = get_step_styles(step, 5)
    
    st.markdown(f"""
    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 30px; background: rgba(15, 23, 42, 0.35); border: 1px solid rgba(255, 255, 255, 0.05); padding: 16px 32px; border-radius: 12px;">
        <div style="display: flex; align-items: center; gap: 10px;">
            <span style="width: 28px; height: 28px; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 0.82rem; {st1_bg}">1</span>
            <span style="font-size: 0.9rem; color: {st1_tc}; {st1_fw}">Concept</span>
        </div>
        <div style="flex-grow: 1; height: 2px; background: rgba(255,255,255,0.06); margin: 0 20px;"></div>
        <div style="display: flex; align-items: center; gap: 10px;">
            <span style="width: 28px; height: 28px; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 0.82rem; {st2_bg}">2</span>
            <span style="font-size: 0.9rem; color: {st2_tc}; {st2_fw}">Style</span>
        </div>
        <div style="flex-grow: 1; height: 2px; background: rgba(255,255,255,0.06); margin: 0 20px;"></div>
        <div style="display: flex; align-items: center; gap: 10px;">
            <span style="width: 28px; height: 28px; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 0.82rem; {st3_bg}">3</span>
            <span style="font-size: 0.9rem; color: {st3_tc}; {st3_fw}">Voice</span>
        </div>
        <div style="flex-grow: 1; height: 2px; background: rgba(255,255,255,0.06); margin: 0 20px;"></div>
        <div style="display: flex; align-items: center; gap: 10px;">
            <span style="width: 28px; height: 28px; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 0.82rem; {st4_bg}">4</span>
            <span style="font-size: 0.9rem; color: {st4_tc}; {st4_fw}">Settings</span>
        </div>
        <div style="flex-grow: 1; height: 2px; background: rgba(255,255,255,0.06); margin: 0 20px;"></div>
        <div style="display: flex; align-items: center; gap: 10px;">
            <span style="width: 28px; height: 28px; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 0.82rem; {st5_bg}">5</span>
            <span style="font-size: 0.9rem; color: {st5_tc}; {st5_fw}">Generate</span>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    # ----------------------------------------------------
    # STEP 1: CREATIVE CONCEPT
    # ----------------------------------------------------
    if step == 1:
        st.markdown("<div class='studio-card'>", unsafe_allow_html=True)
        st.markdown("### Step 1: Creative Concept")
        st.markdown("<p style='color: #94A3B8; font-size: 0.85rem; margin-top: -10px; margin-bottom: 20px;'>Describe your video concept or learning lesson topic in details</p>", unsafe_allow_html=True)
        
        prompt_text = st.text_area(
            "Describe your video idea in detail:",
            value=st.session_state.creator_prompt,
            placeholder="Describe your lesson topic (e.g., How Quantum Computers work, explanation of black holes, etc.)",
            height=130
        )
        st.session_state.creator_prompt = prompt_text
        
        # Suggest Ideas Pills
        st.write("✨ Suggest Ideas")
        sug_col1, sug_col2, sug_col3, sug_col4 = st.columns(4)
        suggestions = {
            "AI in Education": "How AI personalized tutoring is transforming high school classrooms.",
            "Future of Work": "Explain the transition to hybrid remote work and how automation tools assist developers.",
            "Smart Cities": "Detail how smart grids and traffic sensors minimize energy waste in modern cities.",
            "AI in Healthcare": "Explain how neural networks assist doctors in analyzing medical imaging scans."
        }
        
        for idx, (pill, val) in enumerate(suggestions.items()):
            with [sug_col1, sug_col2, sug_col3, sug_col4][idx]:
                if st.button(pill, key=f"sug_btn_{idx}", use_container_width=True):
                    st.session_state.creator_prompt = val
                    st.rerun()
                    
        # Example Prompts Accordion
        st.write("")
        with st.expander("📝 Example Prompts Archive"):
            examples = [
                "Explain how blockchain technology works and how double spending is avoided.",
                "Describe the lifecycle of a medium-sized star from nebula to white dwarf.",
                "How nuclear fusion operates in the core of the Sun to generate solar energies."
            ]
            for id_ex, ex in enumerate(examples):
                col_ex_text, col_ex_act = st.columns([0.85, 0.15])
                col_ex_text.write(f"• *{ex}*")
                if col_ex_act.button("Use Prompt", key=f"use_ex_{id_ex}", type="secondary", use_container_width=True):
                    st.session_state.creator_prompt = ex
                    st.rerun()
                    
        st.markdown("</div>", unsafe_allow_html=True)
        
        # Actions row
        st.write("")
        col_act1, col_act2, col_act3 = st.columns([0.15, 0.7, 0.15])
        with col_act1:
            if st.button("Cancel", key="step1_cancel", use_container_width=True):
                st.session_state.current_page = "Dashboard"
                st.rerun()
        with col_act3:
            if st.button("Next Step", key="step1_next", type="primary", use_container_width=True):
                if not st.session_state.creator_prompt.strip():
                    st.warning("Please specify a topic outline first!")
                else:
                    st.session_state.wizard_step = 2
                    st.rerun()
                    
    # ----------------------------------------------------
    # STEP 2: CHOOSE VIDEO STYLE
    # ----------------------------------------------------
    elif step == 2:
        st.markdown("<div class='studio-card'>", unsafe_allow_html=True)
        st.markdown("### Step 2: Choose Video Style")
        st.markdown("<p style='color: #94A3B8; font-size: 0.85rem; margin-top: -10px; margin-bottom: 24px;'>Select the visual mode layout that best fits your narrative content</p>", unsafe_allow_html=True)
        
        mode_col1, mode_col2, mode_col3 = st.columns(3, gap="medium")
        
        with mode_col1:
            is_std_active = st.session_state.creator_mode == "standard"
            border_std = "#7000FF" if is_std_active else "rgba(255,255,255,0.06)"
            bg_std = "rgba(112, 0, 255, 0.05)" if is_std_active else "rgba(15, 23, 42, 0.3)"
            
            st.markdown(f"""
            <div style="border: 2px solid {border_std}; background: {bg_std}; border-radius: 12px; padding: 24px; min-height: 250px;">
                <div style="display: flex; justify-content: space-between; align-items: center;">
                    <span style="font-size: 2.2rem;">🎬</span>
                    <span style="font-size: 0.72rem; background: rgba(0, 229, 255, 0.15); color: #00E5FF; padding: 2px 8px; border-radius: 12px; font-weight: 600;">⚡ est. ~15s</span>
                </div>
                <h3 style="margin: 10px 0 0 0; color: #FFFFFF; font-size: 1.15rem;">Standard Video</h3>
                <ul style="color: #94A3B8; font-size: 0.82rem; margin-top: 12px; padding-left: 20px; line-height: 1.6;">
                    <li>Realistic slide presentation visuals</li>
                    <li>Sleek dark gradient background overlays</li>
                    <li>Best for educational & explanatory topics</li>
                </ul>
            </div>
            """, unsafe_allow_html=True)
            if st.button("Select Standard", key="sel_std", type="primary" if is_std_active else "secondary", use_container_width=True):
                st.session_state.creator_mode = "standard"
                st.rerun()
                
        with mode_col2:
            is_wb_active = st.session_state.creator_mode == "whiteboard"
            border_wb = "#7000FF" if is_wb_active else "rgba(255,255,255,0.06)"
            bg_wb = "rgba(112, 0, 255, 0.05)" if is_wb_active else "rgba(15, 23, 42, 0.3)"
            
            st.markdown(f"""
            <div style="border: 2px solid {border_wb}; background: {bg_wb}; border-radius: 12px; padding: 24px; min-height: 250px;">
                <div style="display: flex; justify-content: space-between; align-items: center;">
                    <span style="font-size: 2.2rem;">📝</span>
                    <span style="font-size: 0.72rem; background: rgba(0, 229, 255, 0.15); color: #00E5FF; padding: 2px 8px; border-radius: 12px; font-weight: 600;">⚡ est. ~30s</span>
                </div>
                <h3 style="margin: 10px 0 0 0; color: #FFFFFF; font-size: 1.15rem;">Whiteboard Video</h3>
                <ul style="color: #94A3B8; font-size: 0.82rem; margin-top: 12px; padding-left: 20px; line-height: 1.6;">
                    <li>Interactive character sketch rendering</li>
                    <li>Active drawing pen & eraser path simulations</li>
                    <li>Ivory academic notebook canvas background</li>
                </ul>
            </div>
            """, unsafe_allow_html=True)
            if st.button("Select Whiteboard", key="sel_wb", type="primary" if is_wb_active else "secondary", use_container_width=True):
                st.session_state.creator_mode = "whiteboard"
                st.rerun()
                
        with mode_col3:
            is_anim_active = st.session_state.creator_mode == "animated"
            border_anim = "#7000FF" if is_anim_active else "rgba(255,255,255,0.06)"
            bg_anim = "rgba(112, 0, 255, 0.05)" if is_anim_active else "rgba(15, 23, 42, 0.3)"
            
            st.markdown(f"""
            <div style="border: 2px solid {border_anim}; background: {bg_anim}; border-radius: 12px; padding: 24px; min-height: 250px;">
                <div style="display: flex; justify-content: space-between; align-items: center;">
                    <span style="font-size: 2.2rem;">🎨</span>
                    <span style="font-size: 0.72rem; background: rgba(0, 229, 255, 0.15); color: #00E5FF; padding: 2px 8px; border-radius: 12px; font-weight: 600;">⚡ est. ~45s</span>
                </div>
                <h3 style="margin: 10px 0 0 0; color: #FFFFFF; font-size: 1.15rem;">Animated Video</h3>
                <ul style="color: #94A3B8; font-size: 0.82rem; margin-top: 12px; padding-left: 20px; line-height: 1.6;">
                    <li>Procedural geometric graphics rendering</li>
                    <li>Drawing connections, flow node networks</li>
                    <li>Smooth camera zooming & panning translates</li>
                </ul>
            </div>
            """, unsafe_allow_html=True)
            if st.button("Select Animated", key="sel_anim", type="primary" if is_anim_active else "secondary", use_container_width=True):
                st.session_state.creator_mode = "animated"
                st.rerun()
                
        st.markdown("</div>", unsafe_allow_html=True)
        
        # Actions row
        st.write("")
        col_act1, col_act2, col_act3 = st.columns([0.15, 0.7, 0.15])
        with col_act1:
            if st.button("Back", key="step2_back", use_container_width=True):
                st.session_state.wizard_step = 1
                st.rerun()
        with col_act3:
            if st.button("Next Step", key="step2_next", type="primary", use_container_width=True):
                st.session_state.wizard_step = 3
                st.rerun()
                
    # ----------------------------------------------------
    # STEP 3: VOICE SELECTION
    # ----------------------------------------------------
    elif step == 3:
        st.markdown("<div class='studio-card'>", unsafe_allow_html=True)
        st.markdown("### Step 3: Voice Selection")
        st.markdown("<p style='color: #94A3B8; font-size: 0.85rem; margin-top: -10px; margin-bottom: 24px;'>Choose the perfect narrator voice accent and language style for narration</p>", unsafe_allow_html=True)
        
        v_col1, v_col2, v_col3, v_col4 = st.columns(4, gap="medium")
        
        voices_meta = [
            {"key": "female", "name": "Aria (Female)", "desc": "Friendly, Clear & Expressive", "avatar": "👩‍💼"},
            {"key": "male", "name": "Ethan (Male)", "desc": "Deep, Natural & Clear", "avatar": "👨‍💼"},
            {"key": "british", "name": "Narrator", "desc": "Professional British Accent", "avatar": "👩‍🏫"},
            {"key": "hindi", "name": "Priya (Female)", "desc": "Warm, Multilingual Expressive", "avatar": "👩"}
        ]
        
        for idx, vm in enumerate(voices_meta):
            with [v_col1, v_col2, v_col3, v_col4][idx]:
                selected = st.session_state.creator_voice == vm["key"]
                border = "#7000FF" if selected else "rgba(255,255,255,0.06)"
                bg = "rgba(112, 0, 255, 0.05)" if selected else "rgba(15, 23, 42, 0.3)"
                
                st.markdown(f"""
                <div style="border: 2px solid {border}; background: {bg}; border-radius: 12px; padding: 20px; text-align: center; min-height: 180px;">
                    <div style="font-size: 2.2rem; margin-bottom: 8px;">{vm['avatar']}</div>
                    <h4 style="margin: 0; color: #FFFFFF; font-size: 0.95rem;">{vm['name']}</h4>
                    <p style="color: #94A3B8; font-size: 0.78rem; margin-top: 6px; margin-bottom: 12px; line-height: 1.4;">{vm['desc']}</p>
                </div>
                """, unsafe_allow_html=True)
                
                # Selection & Preview buttons
                if st.button("Select Voice", key=f"sel_v_{vm['key']}", type="primary" if selected else "secondary", use_container_width=True):
                    st.session_state.creator_voice = vm["key"]
                    st.rerun()
                    
                if st.button("▶️ Play Preview", key=f"prev_{vm['key']}", type="secondary", use_container_width=True):
                    with st.spinner("Compiling voice..."):
                        from agents.audio_agent import AudioAgent
                        agent = AudioAgent()
                        preview_text = f"Hello! I am {vm['name']} and I'm ready to synthesize your educational script narrator lines."
                        preview_res = agent.generate_voiceover(
                            text=preview_text,
                            voice_name=vm["key"],
                            provider="edge"
                        )
                        st.audio(preview_res["audio_path"], format="audio/mp3", autoplay=True)
                        
        st.markdown("<br>", unsafe_allow_html=True)
        sel_c1, sel_c2 = st.columns(2)
        with sel_c1:
            lang_input = st.selectbox(
                "Narration Language Accent",
                options=["English", "Spanish", "French", "German", "Hindi", "Japanese", "Chinese"],
                index=["English", "Spanish", "French", "German", "Hindi", "Japanese", "Chinese"].index(st.session_state.creator_language)
            )
            st.session_state.creator_language = lang_input
        with sel_c2:
            st.session_state.creator_voice_provider = st.selectbox(
                "Voice Provider Engine",
                options=["edge", "elevenlabs"],
                index=["edge", "elevenlabs"].index(st.session_state.creator_voice_provider)
            )
            
        st.markdown("</div>", unsafe_allow_html=True)
        
        # Actions row
        st.write("")
        col_act1, col_act2, col_act3 = st.columns([0.15, 0.7, 0.15])
        with col_act1:
            if st.button("Back", key="step3_back", use_container_width=True):
                st.session_state.wizard_step = 2
                st.rerun()
        with col_act3:
            if st.button("Next Step", key="step3_next", type="primary", use_container_width=True):
                st.session_state.wizard_step = 4
                st.rerun()
                
    # ----------------------------------------------------
    # STEP 4: VIDEO SETTINGS
    # ----------------------------------------------------
    elif step == 4:
        st.markdown("<div class='studio-card'>", unsafe_allow_html=True)
        st.markdown("### Step 4: Video Settings")
        st.markdown("<p style='color: #94A3B8; font-size: 0.85rem; margin-top: -10px; margin-bottom: 24px;'>Customize visual aspect ratio dimensions, subtitles, and audio mixer soundtrack</p>", unsafe_allow_html=True)
        
        sc_col1, sc_col2 = st.columns(2, gap="large")
        
        with sc_col1:
            st.markdown("#### Layout Dimensions")
            ratio_opt = st.radio(
                "Output Aspect Ratio Select",
                options=["16:9", "9:16", "1:1"],
                format_func=lambda x: "16:9 - Landscape (YouTube)" if x == "16:9" else ("9:16 - Portrait (Shorts/TikTok)" if x == "9:16" else "1:1 - Square (Social Post)"),
                index=["16:9", "9:16", "1:1"].index(st.session_state.creator_aspect_ratio)
            )
            st.session_state.creator_aspect_ratio = ratio_opt
            
            st.markdown("<br>", unsafe_allow_html=True)
            duration_opt = st.slider(
                "Approximate Video Target Duration (minutes)",
                min_value=1,
                max_value=5,
                value=st.session_state.creator_duration
            )
            st.session_state.creator_duration = duration_opt
            
            st.markdown("<br>", unsafe_allow_html=True)
            quality_opt = st.selectbox(
                "Video Compilation Quality Output",
                options=["720p (HD)", "1080p (Full HD)"],
                index=["720p (HD)", "1080p (Full HD)"].index(st.session_state.creator_quality)
            )
            st.session_state.creator_quality = quality_opt
            
        with sc_col2:
            st.markdown("#### Overlay Subtitles")
            sub_toggle = st.toggle("Burn subtitles onto video canvas", value=st.session_state.creator_subtitles)
            st.session_state.creator_subtitles = sub_toggle
            
            sub_style = st.selectbox(
                "Subtitle Font Style",
                options=["Modern Bold", "Elegant Light", "Chalk Handwriting", "Monospace Tech"],
                disabled=not sub_toggle,
                index=["Modern Bold", "Elegant Light", "Chalk Handwriting", "Monospace Tech"].index(st.session_state.creator_subtitle_style)
            )
            st.session_state.creator_subtitle_style = sub_style
            
            st.markdown("<br>#### Ambient Background Music", unsafe_allow_html=True)
            music_toggle = st.toggle("Include background music mix", value=st.session_state.creator_bg_music)
            st.session_state.creator_bg_music = music_toggle
            
            music_theme = st.selectbox(
                "Ambient Music Soundtrack Theme",
                options=["Ambient Inspire", "Synth Wave", "Cinematic Piano", "Lofi Studying"],
                disabled=not music_toggle,
                index=["Ambient Inspire", "Synth Wave", "Cinematic Piano", "Lofi Studying"].index(st.session_state.creator_bg_music_theme)
            )
            st.session_state.creator_bg_music_theme = music_theme
            
            volume_slider = st.slider(
                "Background Music Audio Volume %",
                min_value=0,
                max_value=100,
                value=st.session_state.creator_music_volume,
                disabled=not music_toggle
            )
            st.session_state.creator_music_volume = volume_slider
            
        st.markdown("</div>", unsafe_allow_html=True)
        
        # Actions row
        st.write("")
        col_act1, col_act2, col_act3 = st.columns([0.15, 0.7, 0.15])
        with col_act1:
            if st.button("Back", key="step4_back", use_container_width=True):
                st.session_state.wizard_step = 3
                st.rerun()
        with col_act3:
            if st.button("Next Step", key="step4_next", type="primary", use_container_width=True):
                st.session_state.wizard_step = 5
                st.rerun()

    # ----------------------------------------------------
    # STEP 5: GENERATING YOUR VIDEO
    # ----------------------------------------------------
    elif step == 5:
        st.markdown("<div class='studio-card'>", unsafe_allow_html=True)
        st.markdown("### Step 5: Generating Your Video")
        st.markdown("<p style='color: #94A3B8; font-size: 0.85rem; margin-top: -10px; margin-bottom: 24px;'>Please wait while our collaborative AI agents complete scriptwriting, narrations, image/drawing, and final compilation...</p>", unsafe_allow_html=True)
        
        gen_col1, gen_col2 = st.columns([0.45, 0.55], gap="large")
        
        with gen_col1:
            # Styled Preview Loader Screen
            st.markdown("""
            <div style="
                background: #020617;
                border: 2px dashed rgba(255, 255, 255, 0.08);
                border-radius: 12px;
                display: flex;
                flex-direction: column;
                align-items: center;
                justify-content: center;
                min-height: 250px;
                position: relative;
            ">
                <span style="font-size: 4rem; animation: spin 4s linear infinite;">🧠</span>
                <div style="font-weight: 700; color: #FFFFFF; font-size: 1.1rem; margin-top: 16px;">AI Rendering Agent Pipeline</div>
                <div style="color: #64748B; font-size: 0.8rem; margin-top: 4px;">Assembling frames & mixing soundtracks...</div>
            </div>
            """, unsafe_allow_html=True)
            
            st.write("")
            progress_bar = st.progress(st.session_state.generation_progress)
            status_text = st.empty()
            status_text.write(f"Current Status: **{st.session_state.current_status or 'Pending...'}**")
            
            # Dynamic estimated compilation remaining countdown timer display
            est_total_s = 15 if st.session_state.creator_mode == "standard" else (30 if st.session_state.creator_mode == "whiteboard" else 45)
            rem_s = max(2, round(est_total_s * (1.0 - st.session_state.generation_progress)))
            st.write(f"⚡ Estimated compilation time remaining: **~{rem_s} seconds**")
            
        with gen_col2:
            st.write("📈 Visual Agent Pipeline Flow")
            
            # Glowing flowchart timeline updates dynamically via render_visual_pipeline
            pipeline_visual_container = st.empty()
            pipeline_visual_container.markdown(render_visual_pipeline(st.session_state.generation_progress), unsafe_allow_html=True)
            
            st.write("")
            st.write("📝 Live System Logger Output")
            log_console = st.empty()
            log_text = "\n".join(st.session_state.live_logs[-10:])
            log_console.markdown(f"<div class='terminal-log-container'>{log_text or 'Console starting...'}</div>", unsafe_allow_html=True)
            
        st.markdown("</div>", unsafe_allow_html=True)
        
        # Action Row / Run trigger
        col_act1, col_act2, col_act3 = st.columns([0.15, 0.7, 0.15])
        
        with col_act1:
            if st.button("Cancel", key="step5_cancel", use_container_width=True):
                st.session_state.wizard_step = 4
                st.rerun()
                
        with col_act3:
            # Main generator execution trigger
            if st.button("🚀 Start Engine", key="step5_run", type="primary", use_container_width=True):
                st.session_state.live_logs = []
                st.session_state.generation_progress = 0.0
                st.session_state.current_status = "Initializing..."
                st.session_state.final_video_result = None
                
                # Execution Callback to update placeholders in real-time
                def streamlit_logger(message: str, progress: float):
                    st.session_state.live_logs.append(message)
                    st.session_state.generation_progress = progress
                    st.session_state.current_status = message
                    
                    # Live updates
                    progress_bar.progress(progress)
                    status_text.markdown(f"Current Status: **{message}**")
                    pipeline_visual_container.markdown(render_visual_pipeline(progress), unsafe_allow_html=True)
                    latest_logs = "\n".join(st.session_state.live_logs[-8:])
                    log_console.markdown(f"<div class='terminal-log-container'>{latest_logs}</div>", unsafe_allow_html=True)
                    
                # Run orchestrator
                try:
                    res = orchestrator.generate_video(
                        prompt=st.session_state.creator_prompt,
                        mode=st.session_state.creator_mode,
                        language=st.session_state.creator_language,
                        aspect_ratio=st.session_state.creator_aspect_ratio,
                        voice_name=st.session_state.creator_voice,
                        llm_provider=st.session_state.api_llm_provider,
                        image_provider=st.session_state.api_image_provider,
                        tts_provider=st.session_state.api_tts_provider,
                        logger_callback=streamlit_logger
                    )
                    st.session_state.final_video_result = res
                    st.session_state.wizard_step = "ready"
                    st.success("🎉 Video generated successfully!")
                    st.rerun()
                except Exception as ex:
                    st.error(f"Assembly engine failure: {ex}")
                    st.session_state.live_logs.append(f"[FATAL ERROR] {ex}")
                    latest_logs = "\n".join(st.session_state.live_logs[-8:])
                    log_console.markdown(f"<div class='terminal-log-container'>{latest_logs}</div>", unsafe_allow_html=True)
                    
    # ----------------------------------------------------
    # STEP: READY (YOUR VIDEO IS READY)
    # ----------------------------------------------------
    elif step == "ready":
        st.markdown("<h2 style='color: #00E5FF; margin-bottom: 0px;'>Your Video is Ready! 🎉</h2>", unsafe_allow_html=True)
        st.markdown("<p style='color: #94A3B8; font-size: 0.85rem; margin-top: 0px; margin-bottom: 24px;'>Preview, download, crop, or share your compiled educational explainer video</p>", unsafe_allow_html=True)
        
        ready_col1, ready_col2 = st.columns([1.1, 0.9], gap="large")
        
        res = st.session_state.final_video_result
        with ready_col1:
            st.markdown("<div class='studio-card'>", unsafe_allow_html=True)
            if res and Path(res["video_path"]).exists():
                with open(res["video_path"], "rb") as vf:
                    video_bytes = vf.read()
                st.video(video_bytes)
            else:
                st.error("Error: Could not locate compiled MP4 file output.")
            st.markdown("</div>", unsafe_allow_html=True)
            
        with ready_col2:
            st.markdown("<div class='studio-card' style='height: 100%;'>", unsafe_allow_html=True)
            st.markdown("#### Video Compilation Stats")
            
            if res:
                v_path = Path(res["video_path"])
                try:
                    f_size = f"{v_path.stat().st_size / (1024*1024):.1f} MB"
                except Exception:
                    f_size = "N/A"
                    
                st.markdown(f"""
                <table style="width: 100%; border-collapse: collapse; margin-top: 10px;">
                    <tr style="border-bottom: 1px solid rgba(255,255,255,0.06);">
                        <td style="padding: 10px 0; color: #94A3B8; font-size: 0.85rem;">Project Title</td>
                        <td style="padding: 10px 0; text-align: right; font-weight: 600; color: #FFFFFF; font-size: 0.85rem;">{res.get('title', 'AI Video')}</td>
                    </tr>
                    <tr style="border-bottom: 1px solid rgba(255,255,255,0.06);">
                        <td style="padding: 10px 0; color: #94A3B8; font-size: 0.85rem;">Duration</td>
                        <td style="padding: 10px 0; text-align: right; font-weight: 600; color: #FFFFFF; font-size: 0.85rem;">{res.get('duration', 0.0):.1f} seconds</td>
                    </tr>
                    <tr style="border-bottom: 1px solid rgba(255,255,255,0.06);">
                        <td style="padding: 10px 0; color: #94A3B8; font-size: 0.85rem;">Dimensions</td>
                        <td style="padding: 10px 0; text-align: right; font-weight: 600; color: #FFFFFF; font-size: 0.85rem;">{res.get('aspect_ratio', '16:9')}</td>
                    </tr>
                    <tr style="border-bottom: 1px solid rgba(255,255,255,0.06);">
                        <td style="padding: 10px 0; color: #94A3B8; font-size: 0.85rem;">File Size</td>
                        <td style="padding: 10px 0; text-align: right; font-weight: 600; color: #FFFFFF; font-size: 0.85rem;">{f_size}</td>
                    </tr>
                    <tr>
                        <td style="padding: 10px 0; color: #94A3B8; font-size: 0.85rem;">Created On</td>
                        <td style="padding: 10px 0; text-align: right; font-weight: 600; color: #FFFFFF; font-size: 0.85rem;">{res.get('timestamp', 'N/A')}</td>
                    </tr>
                </table>
                """, unsafe_allow_html=True)
                
                st.write("")
                # Cinematic download button
                st.download_button(
                    label="💾 Download Video File",
                    data=video_bytes,
                    file_name=v_path.name,
                    mime="video/mp4",
                    type="primary",
                    use_container_width=True
                )
                
                # Dynamic action rows
                act_c1, act_c2 = st.columns(2)
                with act_c1:
                    if st.button("✂️ Create Shorts", key="act_shorts", type="secondary", use_container_width=True):
                        st.info("Aspect ratios can be cropped to 9:16 (Shorts) dynamically inside Step 4 settings panel. Try generating another copy as Shorts!")
                with act_c2:
                    if st.button("🔗 Share Video", key="act_share", type="secondary", use_container_width=True):
                        st.success("Copied local sharing link to clipboard!")
                        st.code(f"http://localhost:8501/share/{v_path.stem}", language="text")
                        
                st.write("")
                if st.button("✏️ Edit Video Outline", key="ready_edit", type="secondary", use_container_width=True):
                    st.session_state.wizard_step = 1
                    st.rerun()
                    
                if st.button("🔄 Generate Another Video", key="ready_regen", type="secondary", use_container_width=True):
                    st.session_state.wizard_step = 1
                    st.session_state.creator_prompt = ""
                    st.rerun()
                    
            st.markdown("</div>", unsafe_allow_html=True)

# PAGE 3: HISTORY
elif st.session_state.current_page == "History":
    st.markdown("<h1 style='margin-bottom: 24px;'>Archive & History</h1>", unsafe_allow_html=True)
    
    st.markdown("<div class='studio-card'>", unsafe_allow_html=True)
    
    # Reload records
    history_records = orchestrator.get_history()
    
    if not history_records:
        st.markdown("""
        <div style="display: flex; flex-direction: column; align-items: center; justify-content: center; padding: 40px 0; text-align: center;">
            <span style="font-size: 4rem; opacity: 0.3; margin-bottom: 16px;">📂</span>
            <h4 style="margin: 0; color: #94A3B8;">No video creations found yet</h4>
            <p style="color: #64748B; font-size: 0.85rem; margin-top: 6px; margin-bottom: 20px;">Use the Creator Studio to generate your first educational explainer clip!</p>
        </div>
        """, unsafe_allow_html=True)
        if st.button("🚀 Open Creator Studio", key="hist_empty_goto"):
            st.session_state.current_page = "Creator Studio"
            st.session_state.wizard_step = 1
            st.rerun()
    else:
        # Search and Filters
        filt_col1, filt_col2, filt_col3 = st.columns([0.5, 0.25, 0.25])
        with filt_col1:
            search_query = st.text_input("🔍 Search History by Title or Prompt...", value="")
        with filt_col2:
            mode_filter = st.selectbox("Style Mode Filter", options=["All Styles", "Standard", "Whiteboard", "Animated"])
        with filt_col3:
            sort_order = st.selectbox("Sort Order", options=["Newest First", "Oldest First"])
            
        # Filter & Sort logic
        filtered_records = []
        for r in history_records:
            matches_search = (search_query.lower() in r.get("title", "").lower() or 
                              search_query.lower() in r.get("prompt", "").lower())
            
            matches_mode = (mode_filter == "All Styles" or 
                            mode_filter.lower() == r.get("mode", "").lower())
            
            if matches_search and matches_mode:
                filtered_records.append(r)
                
        if sort_order == "Oldest First":
            filtered_records.reverse()
            
        st.markdown("---")
        
        # Grid list
        if not filtered_records:
            st.warning("No records matched your current query filter selection.")
        else:
            for idx, item in enumerate(filtered_records):
                title = item.get("title", "Untitled Project")
                prompt = item.get("prompt", "")
                mode = item.get("mode", "standard").upper()
                ratio = item.get("aspect_ratio", "16:9")
                duration = item.get("duration", 0.0)
                vpath = item.get("video_path", "")
                timestamp = item.get("timestamp", "N/A")
                
                with st.container():
                    col_det, col_watch = st.columns([0.65, 0.35])
                    with col_det:
                        # Style badges
                        badge_color = "#7000FF" if mode == "STANDARD" else ("#00E5FF" if mode == "WHITEBOARD" else "#3B82F6")
                        st.markdown(f"""
                        <h4 style="margin: 0; color: #FFFFFF;">{idx+1}. {title} 
                            <span style="background: {badge_color}; color: #FFFFFF; font-size: 0.72rem; padding: 2px 8px; border-radius: 4px; margin-left: 8px;">{mode}</span>
                        </h4>
                        <p style="color: #94A3B8; font-size: 0.82rem; margin: 6px 0 12px 0;"><strong>Prompt:</strong> <i>"{prompt}"</i></p>
                        <p style="color: #64748B; font-size: 0.75rem;">⏱️ Duration: <strong>{duration:.1f}s</strong> | 📐 Aspect: <strong>{ratio}</strong> | 📅 Created: <strong>{timestamp}</strong></p>
                        """, unsafe_allow_html=True)
                        
                    with col_watch:
                        if Path(vpath).exists():
                            with open(vpath, "rb") as hf:
                                hbytes = hf.read()
                            # Direct download
                            st.download_button(
                                label="💾 Download MP4",
                                data=hbytes,
                                file_name=Path(vpath).name,
                                mime="video/mp4",
                                key=f"dl_hist_{idx}"
                            )
                            # Watch
                            with st.expander("▶️ Watch Clip Player"):
                                st.video(hbytes)
                        else:
                            st.write("⚠️ *Source clip output file was deleted or moved.*")
                            
                    st.markdown("<hr style='border-color: rgba(255,255,255,0.06);'>", unsafe_allow_html=True)
                    
    st.markdown("</div>", unsafe_allow_html=True)

# PAGE 4: TEMPLATES
elif st.session_state.current_page == "Templates":
    st.markdown("<h1 style='margin-bottom: 24px;'>Visual Layout Templates</h1>", unsafe_allow_html=True)
    st.markdown("<div class='studio-card'>", unsafe_allow_html=True)
    st.markdown("<p style='color: #94A3B8; font-size: 0.85rem;'>Browse design-styled presets to quickly boot creation parameters</p>", unsafe_allow_html=True)
    
    t_grid1, t_grid2 = st.columns(2, gap="medium")
    
    with t_grid1:
        st.markdown("""
        <div style="background: rgba(15, 23, 42, 0.3); border: 1px solid rgba(255,255,255,0.05); border-radius: 12px; padding: 20px; min-height: 160px; margin-bottom: 16px;">
            <h4 style="margin: 0; color: #FFFFFF;">📚 Cyberpunk History</h4>
            <p style="color: #7000FF; font-size: 0.78rem; font-weight:600; margin: 4px 0 8px 0;">Standard Mode</p>
            <p style="color: #94A3B8; font-size: 0.8rem; line-height: 1.4;">Uses high-contrast neon cyan and magenta titles with technical font layouts. Ideal for digital history lessons.</p>
        </div>
        """, unsafe_allow_html=True)
        if st.button("Use Cyberpunk Style", type="secondary", use_container_width=True):
            st.session_state.creator_mode = "standard"
            st.session_state.creator_prompt = "Describe the rise of personal computers in the 1980s and the cyberpunk aesthetic."
            st.session_state.current_page = "Creator Studio"
            st.session_state.wizard_step = 1
            st.rerun()
            
        st.markdown("""
        <div style="background: rgba(15, 23, 42, 0.3); border: 1px solid rgba(255,255,255,0.05); border-radius: 12px; padding: 20px; min-height: 160px;">
            <h4 style="margin: 0; color: #FFFFFF;">📝 Academic Chalkboard</h4>
            <p style="color: #00E5FF; font-size: 0.78rem; font-weight:600; margin: 4px 0 8px 0;">Whiteboard Mode</p>
            <p style="color: #94A3B8; font-size: 0.8rem; line-height: 1.4;">Renders chalkboard drawings with white handwriting scribbles on classical blackboard coordinates.</p>
        </div>
        """, unsafe_allow_html=True)
        if st.button("Use Chalkboard Style", type="secondary", use_container_width=True):
            st.session_state.creator_mode = "whiteboard"
            st.session_state.creator_prompt = "Draw a schematic graph explaining supply and demand curves in macroeconomics."
            st.session_state.current_page = "Creator Studio"
            st.session_state.wizard_step = 1
            st.rerun()
            
    with t_grid2:
        st.markdown("""
        <div style="background: rgba(15, 23, 42, 0.3); border: 1px solid rgba(255,255,255,0.05); border-radius: 12px; padding: 20px; min-height: 160px; margin-bottom: 16px;">
            <h4 style="margin: 0; color: #FFFFFF;">💼 Slate Presentation</h4>
            <p style="color: #7000FF; font-size: 0.78rem; font-weight:600; margin: 4px 0 8px 0;">Standard Mode</p>
            <p style="color: #94A3B8; font-size: 0.8rem; line-height: 1.4;">Clean executive fonts and harmonic grey-slate layouts. Best for professional agency outlines.</p>
        </div>
        """, unsafe_allow_html=True)
        if st.button("Use Slate Style", type="secondary", use_container_width=True):
            st.session_state.creator_mode = "standard"
            st.session_state.creator_prompt = "Summarize the 3 key pillars of sustainable corporate growth metrics."
            st.session_state.current_page = "Creator Studio"
            st.session_state.wizard_step = 1
            st.rerun()
            
        st.markdown("""
        <div style="background: rgba(15, 23, 42, 0.3); border: 1px solid rgba(255,255,255,0.05); border-radius: 12px; padding: 20px; min-height: 160px;">
            <h4 style="margin: 0; color: #FFFFFF;">⚙️ Process Diagrams</h4>
            <p style="color: #3B82F6; font-size: 0.78rem; font-weight:600; margin: 4px 0 8px 0;">Animated Mode</p>
            <p style="color: #94A3B8; font-size: 0.8rem; line-height: 1.4;">Generates processing blocks, arrows, connectors, flow direction indicators, and smooth camera translates.</p>
        </div>
        """, unsafe_allow_html=True)
        if st.button("Use Process Diagrams Style", type="secondary", use_container_width=True):
            st.session_state.creator_mode = "animated"
            st.session_state.creator_prompt = "Draw a process diagram showing how water cycles through evaporation, condensation, and precipitation."
            st.session_state.current_page = "Creator Studio"
            st.session_state.wizard_step = 1
            st.rerun()
            
    st.markdown("</div>", unsafe_allow_html=True)

# PAGE 5: ASSETS
elif st.session_state.current_page == "Assets":
    st.markdown("<h1 style='margin-bottom: 24px;'>Assets Manager</h1>", unsafe_allow_html=True)
    st.markdown("<div class='studio-card'>", unsafe_allow_html=True)
    st.markdown("<p style='color: #94A3B8; font-size: 0.85rem;'>Preview and configure default drawing icons and background canvases for the whiteboard simulator</p>", unsafe_allow_html=True)
    
    asset_files = [
        {"name": "hand.png", "title": "Hand Drawing Brush Overlay", "desc": "Brush png overlaid on frame coordinates to draw sketches"},
        {"name": "eraser.png", "title": "Eraser Tool Overlay", "desc": "Eraser image used during clear canvas sweeps"},
        {"name": "notebook_bg.png", "title": "Notebook Canvas Backdrop", "desc": "Paper texture backdrop utilized as background texture"}
    ]
    
    as_col1, as_col2 = st.columns([0.65, 0.35], gap="large")
    
    with as_col1:
        st.markdown("#### Loaded Canvas Assets")
        for idx, af in enumerate(asset_files):
            fpath = settings.ASSETS_DIR / af["name"]
            st.markdown(f"**{af['title']}** (`{af['name']}`)")
            st.write(af["desc"])
            
            if fpath.exists():
                try:
                    st.image(str(fpath), width=200 if "bg" not in af["name"] else 300)
                except Exception as e:
                    st.warning(f"Error displaying preview: {e}")
            else:
                st.error("Asset not generated yet. Run the default asset generator to initialize.")
                
            st.markdown("<hr style='border-color: rgba(255,255,255,0.06);'>", unsafe_allow_html=True)
            
    with as_col2:
        st.markdown("#### Upload Custom Asset")
        st.markdown("<p style='color: #94A3B8; font-size: 0.8rem;'>Upload custom image replacement files (PNG format only)</p>", unsafe_allow_html=True)
        
        target_asset = st.selectbox("Target Asset to Replace", options=["hand.png", "eraser.png", "notebook_bg.png"])
        uploaded_image = st.file_uploader("Choose PNG image file...", type=["png"])
        
        if uploaded_image is not None:
            if st.button("Apply Asset Replacement", type="primary", use_container_width=True):
                dest_path = settings.ASSETS_DIR / target_asset
                try:
                    with open(dest_path, "wb") as f:
                        f.write(uploaded_image.getbuffer())
                    st.success(f"Asset `{target_asset}` updated successfully!")
                    st.rerun()
                except Exception as e:
                    st.error(f"Failed to replace asset: {e}")
                    
        st.write("")
        if st.button("🔄 Regenerate Default Assets", type="secondary", use_container_width=True):
            try:
                from utils.asset_generator import generate_default_assets
                generate_default_assets(settings.ASSETS_DIR, force=True)
                st.success("Default assets regenerated successfully!")
                st.rerun()
            except Exception as e:
                st.error(f"Failed to regenerate assets: {e}")
                
    st.markdown("</div>", unsafe_allow_html=True)

# PAGE 6: BRAND KIT
elif st.session_state.current_page == "Brand Kit":
    st.markdown("<h1 style='margin-bottom: 24px;'>Brand Kit</h1>", unsafe_allow_html=True)
    st.markdown("<div class='studio-card'>", unsafe_allow_html=True)
    st.markdown("<p style='color: #94A3B8; font-size: 0.85rem;'>Ensure consistent branding parameters across all compiled explainer video outputs</p>", unsafe_allow_html=True)
    
    bk_c1, bk_c2 = st.columns(2, gap="large")
    
    with bk_c1:
        st.markdown("#### Brand Typography")
        font_opt = st.selectbox(
            "Primary Font family style",
            options=["Plus Jakarta Sans (Modern)", "Space Grotesk (Tech)", "Inter (Clean Sans-Serif)", "Playfair Display (Serif Classic)"]
        )
        
        st.markdown("<br>#### Brand Color Palette", unsafe_allow_html=True)
        theme_opt = st.selectbox(
            "Visual Palette Theme",
            options=["Deep Midnight (Violet & Cyan Accent)", "Nordic Forest (Sage & Mint Accent)", "Volcanic Orange (Neon Orange Accent)"]
        )
        
    with bk_c2:
        st.markdown("#### Custom Watermark Overlay")
        st.markdown("<p style='color: #94A3B8; font-size: 0.8rem;'>Upload an image to overlay onto the top-right corner of all scene videos</p>", unsafe_allow_html=True)
        
        watermark_img = st.file_uploader("Upload Watermark Icon (PNG)", type=["png"])
        watermark_opacity = st.slider("Watermark Opacity %", min_value=10, max_value=100, value=30)
        
    st.write("")
    if st.button("Save Brand Settings", type="primary"):
        st.success("Brand Kit saved programmatically (Mock Integration)!")
        
    st.markdown("</div>", unsafe_allow_html=True)

# PAGE 7: API KEYS
elif st.session_state.current_page == "API Keys":
    st.markdown("<h1 style='margin-bottom: 24px;'>Credentials Dashboard</h1>", unsafe_allow_html=True)
    st.markdown("<div class='studio-card'>", unsafe_allow_html=True)
    st.markdown("<p style='color: #94A3B8; font-size: 0.85rem; margin-top: -10px; margin-bottom: 24px;'>Configure API connections. Fallback mock generation engines will trigger if fields are left empty.</p>", unsafe_allow_html=True)
    
    # Text input password inputs
    g_key = st.text_input("Google Gemini API Key", value=settings.GEMINI_API_KEY, type="password")
    o_key = st.text_input("OpenAI API Key", value=settings.OPENAI_API_KEY, type="password")
    gr_key = st.text_input("Groq API Key", value=settings.GROQ_API_KEY, type="password")
    el_key = st.text_input("ElevenLabs API Key", value=settings.ELEVENLABS_API_KEY, type="password")
    as_key = st.text_input("AssemblyAI API Key", value=settings.ASSEMBLYAI_API_KEY, type="password")
    
    st.markdown("---")
    st.markdown("#### Live Connection Status")
    
    def get_status_dot(key_val):
        if key_val and len(key_val.strip()) > 3:
            return "🟢 <span style='color: #10B981; font-weight:600; margin-left: 6px;'>Connected</span>"
        else:
            return "🔴 <span style='color: #EF4444; font-weight:600; margin-left: 6px;'>Disconnected (Mock Fallback Active)</span>"
            
    st.markdown(f"• **OpenAI Connector API**: {get_status_dot(o_key)}", unsafe_allow_html=True)
    st.markdown(f"• **Google Gemini API**: {get_status_dot(g_key)}", unsafe_allow_html=True)
    st.markdown(f"• **Groq Llama-3 compiler**: {get_status_dot(gr_key)}", unsafe_allow_html=True)
    st.markdown(f"• **ElevenLabs Synthesizer**: {get_status_dot(el_key)}", unsafe_allow_html=True)
    st.markdown(f"• **AssemblyAI SRT segmenter**: {get_status_dot(as_key)}", unsafe_allow_html=True)
    
    st.write("")
    if st.button("💾 Save Credentials & Update API Key Configs", type="primary"):
        save_api_credentials(g_key, o_key, gr_key, el_key, as_key)
        st.success("Credentials saved to settings and written to .env file!")
        st.rerun()
        
    st.markdown("</div>", unsafe_allow_html=True)

# PAGE 8: SETTINGS
elif st.session_state.current_page == "Settings":
    st.markdown("<h1 style='margin-bottom: 24px;'>General Settings</h1>", unsafe_allow_html=True)
    
    st.markdown("<div class='studio-card'>", unsafe_allow_html=True)
    st.markdown("#### Engine Settings")
    
    llm_opt = st.selectbox(
        "Default Script LLM writer provider", 
        ["gemini", "openai", "groq", "mock"], 
        index=["gemini", "openai", "groq", "mock"].index(st.session_state.api_llm_provider)
    )
    st.session_state.api_llm_provider = llm_opt
    
    img_opt = st.selectbox(
        "Default Visual Illustrator provider", 
        ["local", "dalle"], 
        index=["local", "dalle"].index(st.session_state.api_image_provider),
        help="Use Local to generate beautiful gradient layouts, or OpenAI DALL-E to generate AI illustrations."
    )
    st.session_state.api_image_provider = img_opt
    
    tts_opt = st.selectbox(
        "Default Voice Synthesizer provider", 
        ["edge", "elevenlabs"], 
        index=["edge", "elevenlabs"].index(st.session_state.api_tts_provider)
    )
    st.session_state.api_tts_provider = tts_opt
    
    st.markdown("---")
    st.markdown("#### System Cache & Cleanup")
    st.markdown("<p style='color: #94A3B8; font-size: 0.85rem;'>Remove cached scripts, audio fragments, and compiled test videos to free workspace storage space.</p>", unsafe_allow_html=True)
    
    if st.button("🧹 Clear Workspace Cache & Temporary Files", type="secondary", use_container_width=True):
        try:
            # Clear script caches in cache dir
            for cache_file in settings.CACHE_DIR.glob("*.json"):
                cache_file.unlink()
            # Delete generated audios/images in output dir but keep history
            for file in settings.OUTPUT_DIR.iterdir():
                if file.is_file() and file.name != "history.json":
                    file.unlink()
            st.success("Successfully cleared all workspace caches and outputs!")
        except Exception as e:
            st.error(f"Error clearing cache files: {e}")
            
    st.write("")
    if st.button("Save System Configurations", type="primary"):
        save_api_credentials(settings.GEMINI_API_KEY, settings.OPENAI_API_KEY, settings.GROQ_API_KEY, settings.ELEVENLABS_API_KEY, settings.ASSEMBLYAI_API_KEY)
        st.success("Operational engine presets successfully saved!")
        st.rerun()
        
    st.markdown("</div>", unsafe_allow_html=True)
