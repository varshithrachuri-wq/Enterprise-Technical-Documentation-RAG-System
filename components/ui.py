import streamlit as st

class UI:
    PRIMARY_COLOR = "#00F2FE"       # Cyan Neon
    SECONDARY_COLOR = "#4FACFE"     # Electric Blue
    BG_DARK_COLOR = "#0B0F19"       # Deep Slate Blue
    CARD_DARK_COLOR = "#172A45"     # Carbon Navy
    
    @staticmethod
    def inject_custom_css(dark_mode: bool = True):
        """Injects custom CSS to override default styles and create a premium design."""
        
        # Determine theme variables
        if dark_mode:
            bg_color = UI.BG_DARK_COLOR
            card_bg = "rgba(23, 42, 69, 0.6)"
            card_border = "rgba(0, 242, 254, 0.15)"
            text_color = "#E2E8F0"
            subtext_color = "#94A3B8"
            card_shadow = "0 8px 32px 0 rgba(0, 0, 0, 0.3)"
            sidebar_bg = "#070A13"
            primary_theme = UI.PRIMARY_COLOR
            secondary_theme = UI.SECONDARY_COLOR
            glow_header_grad = f"linear-gradient(135deg, #FFF 30%, {UI.PRIMARY_COLOR} 100%)"
        else:
            bg_color = "#F8FAFC"
            card_bg = "rgba(255, 255, 255, 0.85)"
            card_border = "rgba(79, 172, 254, 0.2)"
            text_color = "#0F172A"
            subtext_color = "#475569"
            card_shadow = "0 8px 32px 0 rgba(148, 163, 184, 0.15)"
            sidebar_bg = "#F1F5F9"
            primary_theme = "#0F766E"
            secondary_theme = "#1D4ED8"
            glow_header_grad = f"linear-gradient(135deg, #0F172A 30%, #1D4ED8 100%)"

        custom_css = f"""
        <style>
            /* Global settings */
            @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700&display=swap');
            
            .stApp {{
                background-color: {bg_color};
                color: {text_color};
                font-family: 'Outfit', -apple-system, BlinkMacSystemFont, sans-serif;
            }}
            
            /* Text elements contrast override */
            h1, h2, h3, h4, h5, h6, p, li, strong {{
                color: {text_color} !important;
            }}
            
            /* Sidebar Styling */
            [data-testid="stSidebar"] {{
                background-color: {sidebar_bg} !important;
                border-right: 1px solid {card_border} !important;
                color: {text_color} !important;
            }}
            [data-testid="stSidebar"] p, [data-testid="stSidebar"] span, [data-testid="stSidebar"] strong, [data-testid="stSidebar"] label {{
                color: {text_color} !important;
            }}
            [data-testid="stSidebar"] button {{
                border-radius: 8px !important;
            }}
            
            /* Glassmorphism card */
            .glass-card {{
                background: {card_bg};
                backdrop-filter: blur(12px);
                -webkit-backdrop-filter: blur(12px);
                border-radius: 16px;
                border: 1px solid {card_border};
                box-shadow: {card_shadow};
                padding: 24px;
                margin-bottom: 20px;
                transition: transform 0.2s ease-in-out, box-shadow 0.2s ease-in-out;
            }}
            
            .glass-card:hover {{
                transform: translateY(-2px);
                box-shadow: 0 12px 40px 0 rgba(79, 172, 254, 0.1);
            }}
            
            /* Metrics grid */
            .metric-value {{
                font-size: 32px;
                font-weight: 700;
                background: linear-gradient(135deg, {primary_theme} 0%, {secondary_theme} 100%);
                -webkit-background-clip: text;
                -webkit-text-fill-color: transparent;
                margin-bottom: 4px;
            }}
            
            .metric-label {{
                font-size: 14px;
                font-weight: 500;
                color: {subtext_color};
                text-transform: uppercase;
                letter-spacing: 0.05em;
            }}
            
            .metric-desc {{
                font-size: 11px;
                color: {subtext_color};
                opacity: 0.8;
                margin-top: 4px;
            }}
            
            /* Status Indicators */
            .status-badge {{
                display: inline-block;
                padding: 4px 10px;
                border-radius: 9999px;
                font-size: 11px;
                font-weight: 600;
                text-transform: uppercase;
            }}
            
            .status-active {{
                background-color: rgba(16, 185, 129, 0.15);
                color: #10B981;
                border: 1px solid rgba(16, 185, 129, 0.2);
            }}
            
            .status-inactive {{
                background-color: rgba(239, 68, 68, 0.15);
                color: #EF4444;
                border: 1px solid rgba(239, 68, 68, 0.2);
            }}
            
            /* Form Labels */
            label, .stWidgetLabel p, div[data-testid="stWidgetLabel"] p {{
                color: {text_color} !important;
                font-weight: 500 !important;
            }}
            
            /* Inputs and text areas override */
            div[data-baseweb="input"], div[data-baseweb="textarea"], div[data-baseweb="select"] {{
                background-color: {card_bg} !important;
                border: 1px solid {card_border} !important;
                border-radius: 8px !important;
                color: {text_color} !important;
            }}
            input, textarea, select {{
                color: {text_color} !important;
                background-color: transparent !important;
            }}
            input::placeholder, textarea::placeholder {{
                color: {subtext_color} !important;
                opacity: 0.6 !important;
            }}
            
            /* Dropdowns and select options popover */
            div[data-baseweb="popover"] ul, ul[role="listbox"] {{
                background-color: {sidebar_bg} !important;
                border: 1px solid {card_border} !important;
            }}
            div[data-baseweb="popover"] li, li[role="option"] {{
                color: {text_color} !important;
            }}
            div[data-baseweb="popover"] li:hover, li[role="option"]:hover {{
                background-color: {card_bg} !important;
            }}
            
            /* Slider component */
            div[data-testid="stSlider"] p, div[data-testid="stSlider"] span {{
                color: {text_color} !important;
            }}
            
            /* Chat message styling overrides */
            div[data-testid="stChatMessage"] {{
                background-color: {card_bg} !important;
                border: 1px solid {card_border} !important;
                border-radius: 12px !important;
                color: {text_color} !important;
            }}
            div[data-testid="stChatMessage"] p, div[data-testid="stChatMessage"] span, div[data-testid="stChatMessage"] strong {{
                color: {text_color} !important;
            }}
            
            /* Tabs Styling */
            button[data-baseweb="tab"] {{
                background-color: transparent !important;
                border: none !important;
            }}
            button[data-baseweb="tab"] p {{
                color: {subtext_color} !important;
                font-weight: 600 !important;
                transition: color 0.2s ease-in-out !important;
            }}
            button[data-baseweb="tab"][aria-selected="true"] {{
                border-bottom: 2px solid {primary_theme} !important;
            }}
            button[data-baseweb="tab"][aria-selected="true"] p {{
                color: {primary_theme} !important;
            }}
            button[data-baseweb="tab"]:hover p {{
                color: {primary_theme} !important;
            }}
            
            /* Custom buttons styling */
            .stButton button {{
                background-color: {card_bg} !important;
                color: {text_color} !important;
                border: 1px solid {card_border} !important;
                border-radius: 8px !important;
                transition: all 0.2s ease-in-out !important;
            }}
            .stButton button:hover {{
                border-color: {primary_theme} !important;
                color: {primary_theme} !important;
                background-color: rgba(0, 242, 254, 0.05) !important;
                transform: translateY(-1px);
            }}
            .stButton button:active {{
                transform: translateY(0);
            }}
            
            /* Primary kind buttons style */
            .stButton button[kind="primary"] {{
                background: linear-gradient(135deg, {primary_theme} 0%, {secondary_theme} 100%) !important;
                color: {bg_color} !important;
                border: none !important;
                font-weight: 600 !important;
            }}
            .stButton button[kind="primary"]:hover {{
                box-shadow: 0 4px 12px rgba(0, 242, 254, 0.3) !important;
                color: {bg_color} !important;
            }}
            
            /* Custom headers */
            .glow-header {{
                font-size: 28px;
                font-weight: 700;
                margin-bottom: 24px;
                background: {glow_header_grad};
                -webkit-background-clip: text;
                -webkit-text-fill-color: transparent;
            }}
            
            /* Scrollbar styling */
            ::-webkit-scrollbar {{
                width: 6px;
                height: 6px;
            }}
            ::-webkit-scrollbar-track {{
                background: transparent;
            }}
            ::-webkit-scrollbar-thumb {{
                background: {card_border};
                border-radius: 10px;
            }}
            ::-webkit-scrollbar-thumb:hover {{
                background: {primary_theme};
            }}
        </style>
        """
        st.markdown(custom_css, unsafe_allow_html=True)

    @staticmethod
    def render_metric_card(title: str, value: str | int, desc: str = "", icon: str = ""):
        """Renders a beautiful glassmorphic metric card."""
        icon_html = f"<span style='float: right; font-size: 24px;'>{icon}</span>" if icon else ""
        html = f"""
        <div class="glass-card">
            {icon_html}
            <div class="metric-value">{value}</div>
            <div class="metric-label">{title}</div>
            {"<div class='metric-desc'>" + desc + "</div>" if desc else ""}
        </div>
        """
        st.markdown(html, unsafe_allow_html=True)

    @staticmethod
    def render_status_badge(active: bool, text: str = ""):
        """Renders a modern status indicator badge."""
        if active:
            badge_class = "status-active"
            display_text = text if text else "Active"
        else:
            badge_class = "status-inactive"
            display_text = text if text else "Inactive/Not Configured"
            
        html = f'<span class="status-badge {badge_class}">{display_text}</span>'
        st.markdown(html, unsafe_allow_html=True)
        
    @staticmethod
    def display_typing_animation():
        """Renders a dynamic typing loading animation for waiting states."""
        dark_mode = st.session_state.get("dark_mode", True)
        dot_color = "#00F2FE" if dark_mode else "#0F766E"
        typing_css = f"""
        <style>
            .typing-container {{
                display: flex;
                align-items: center;
                margin-top: 10px;
                padding-left: 10px;
            }}
            .dot {{
                height: 8px;
                width: 8px;
                background-color: {dot_color};
                border-radius: 50%;
                display: inline-block;
                margin-right: 5px;
                animation: bounce 1.4s infinite ease-in-out both;
            }}
            .dot:nth-child(1) {{ animation-delay: -0.32s; }}
            .dot:nth-child(2) {{ animation-delay: -0.16s; }}
            
            @keyframes bounce {{
                0%, 80%, 100% {{ transform: scale(0); }}
                40% {{ transform: scale(1.0); }}
            }}
        </style>
        <div class="typing-container">
            <div class="dot"></div>
            <div class="dot"></div>
            <div class="dot"></div>
            <span style="font-size: 12px; color: #94A3B8; margin-left: 5px; font-style: italic;">RAG pipeline processing...</span>
        </div>
        """
        st.markdown(typing_css, unsafe_allow_html=True)

    @staticmethod
    def copy_to_clipboard_button(text_to_copy: str, key_suffix: str = ""):
        """Renders a simple javascript-based copy to clipboard button."""
        # Clean quotes
        cleaned_text = text_to_copy.replace("'", "\\'").replace("\n", "\\n")
        button_id = f"copy-btn-{key_suffix}"
        
        dark_mode = st.session_state.get("dark_mode", True)
        btn_color = "#00F2FE" if dark_mode else "#0F766E"
        border_color = "rgba(0, 242, 254, 0.3)" if dark_mode else "rgba(15, 118, 110, 0.3)"
        hover_bg = "rgba(0, 242, 254, 0.1)" if dark_mode else "rgba(15, 118, 110, 0.1)"
        
        js_code = f"""
        <button id="{button_id}" class="stButton" style="padding: 4px 8px; font-size: 12px; border-radius: 6px; border: 1px solid {border_color}; background: transparent; color: {btn_color}; cursor: pointer; margin-top: 8px; transition: all 0.2s ease-in-out;">
            Copy Response
        </button>
        <script>
            const btnEl = document.getElementById('{button_id}');
            btnEl.addEventListener('mouseenter', function() {{
                this.style.backgroundColor = '{hover_bg}';
            }});
            btnEl.addEventListener('mouseleave', function() {{
                this.style.backgroundColor = 'transparent';
            }});
            btnEl.addEventListener('click', function() {{
                navigator.clipboard.writeText('{cleaned_text}');
                this.innerText = 'Copied!';
                let btn = this;
                setTimeout(function() {{
                    btn.innerText = 'Copy Response';
                }}, 2000);
            }});
        </script>
        """
        st.components.v1.html(js_code, height=45)
