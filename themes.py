import streamlit as st

THEMES = {
    "Clean medical": dict(bg="#F6F1EA", card="#FFFFFF", border="#E6DED4", text="#16263D", muted="#526176",
                          accent="#0E8C92", dark="#0E8C92", on="#FFFFFF", radius=12, extra=""),
    "Glass": dict(bg="linear-gradient(135deg,#DCE8FF 0%,#EAD9FF 50%,#FFE0EC 100%)", card="rgba(255,255,255,0.55)",
                  border="rgba(255,255,255,0.8)", text="#1B2340", muted="#4A5578", accent="#5B6CFF", dark="#3A44B8",
                  on="#FFFFFF", radius=18, extra="backdrop-filter:blur(14px);-webkit-backdrop-filter:blur(14px);"),
    "Dark tech": dict(bg="#0B1220", card="#141E30", border="#24324A", text="#E6EDF5", muted="#93A4BD",
                      accent="#38BDF8", dark="#7DD3FC", on="#06121F", radius=10, extra=""),
    "Soft skincare": dict(bg="#FFF5F8", card="#FFFFFF", border="#F4DCE6", text="#3B2A3F", muted="#7E6A85",
                          accent="#B5548A", dark="#8E3B68", on="#FFFFFF", radius=20,
                          extra="box-shadow:0 2px 6px rgba(181,84,138,.08);"),
}

def css(name):
    t = THEMES.get(name, THEMES["Clean medical"])
    cards = ("div[data-testid='stMetric'],"
             "section[data-testid='stFileUploaderDropzone'],div[data-testid='stVerticalBlockBorderWrapper']")
    return f"""<style>
:root{{color-scheme:light;--app-bg:{t['bg']};--app-surface:{t['card']};--app-border:{t['border']};
  --app-text:{t['text']};--app-muted:{t['muted']};--app-accent:{t['accent']};}}
html,body,.stApp,[data-testid='stAppViewContainer'],[data-testid='stMain']{{background:{t['bg']}!important;color:{t['text']}!important;}}
.stApp,.stApp p,.stApp label,.stApp li,.stApp span,.stApp h1,.stApp h2,.stApp h3,.stApp h4,.stApp h5,.stApp h6,
.stApp [data-testid='stMarkdownContainer'],.stApp [data-testid='stMarkdownContainer'] *{{color:{t['text']};}}
.stApp small,.stApp [data-testid='stCaptionContainer'],div[data-testid='stMetricLabel'] p{{color:{t['muted']}!important;}}
header[data-testid='stHeader']{{background:transparent;}}
header[data-testid='stHeader'] [data-testid='stToolbar']{{visibility:visible!important;opacity:1!important;}}
section[data-testid='stSidebar'],section[data-testid='stSidebar'] [data-testid='stSidebarContent']{{
  background:linear-gradient(180deg,#0E8C92 0%,#0A6F77 100%)!important;
  border-right:1px solid #0A6F77;min-height:100vh;}}
section[data-testid='stSidebar'] h3{{font-size:1.05rem;font-weight:600;color:#F2F7F6!important;}}
section[data-testid='stSidebar'] h2{{color:#FFFFFF!important;}}
section[data-testid='stSidebar'] [data-testid='stMarkdownContainer'] *,
section[data-testid='stSidebar'] [data-testid='stWidgetLabel'],
section[data-testid='stSidebar'] [data-testid='stWidgetLabel'] *{{
  color:#F2F7F6!important;}}
section[data-testid='stSidebar'] p,section[data-testid='stSidebar'] span,
section[data-testid='stSidebar'] li,section[data-testid='stSidebar'] small,
section[data-testid='stSidebar'] [data-testid='stCaptionContainer']{{
  color:#F2F7F6!important;}}
#MainMenu,div[data-testid='stAppDeployButton'],button[data-testid='stAppDeployButton']{{visibility:hidden;}}
.block-container{{padding-top:1rem;padding-bottom:2rem;max-width:1440px;}}
.brand{{display:flex;align-items:baseline;gap:12px;margin-bottom:1rem;}}
.brand b{{font-size:28px;font-weight:700;color:{t['dark']};letter-spacing:.2px;}}
.brand span{{font-size:14px;color:{t['muted']};}}
{cards}{{background:{t['card']};border:1px solid {t['border']};border-radius:12px;box-shadow:0 2px 8px rgba(22,38,61,.04);}}
div[data-testid='stMetric']{{padding:12px 16px;}}
div[data-testid='stMetricValue']{{font-size:1.5rem;font-weight:600;}}
div[data-testid='stMetricLabel']{{overflow:visible;}}
div[data-testid='stMetricLabel'] p{{font-size:.8rem;white-space:normal;overflow:visible;text-overflow:clip;}}
div[data-testid='stImage']{{max-width:560px;margin-left:auto;margin-right:auto;}}
div[data-testid='stImage'] img{{border-radius:6px;max-width:100%;max-height:560px;object-fit:contain;object-position:center;}}
body:has(.agesense-result-marker) div[data-testid='stCameraInput']:has(img) div:has(> img),
body:has(.agesense-result-marker) div[data-testid='stCameraInput']:has(img) [data-testid='stImage']{{
  height:0!important;min-height:0!important;padding:0!important;margin:0!important;overflow:hidden!important;}}
body:has(.agesense-result-marker) div[data-testid='stCameraInput']:has(img) img,
body:has(.agesense-result-marker) div[data-testid='stFileUploader'] img{{display:none!important;}}
.st-key-login_panel{{width:min(420px,100%);min-height:calc(100vh - 32px);margin:0 auto;padding:32px;
  box-sizing:border-box;display:flex;flex-direction:column;justify-content:center;gap:12px;
  background:#FFFFFF;border:1px solid #E3E8E8;border-radius:16px;box-shadow:0 12px 36px rgba(22,38,61,.12);}}
.st-key-login_brand{{display:flex;flex-direction:column;align-items:center;gap:8px;margin-bottom:8px;text-align:center;}}
.st-key-login_brand [data-testid='stMarkdownContainer'] span{{
  color:#0E8C92!important;font-size:42px!important;line-height:1!important;}}
.login-brand-text{{display:flex;flex-direction:column;align-items:center;gap:6px;}}
.login-brand-text strong{{color:#16263D;font-size:24px;letter-spacing:.03em;}}
.login-brand-text small{{color:#526176;font-size:14px;}}
.st-key-login_panel [data-testid='stTabs'],
.st-key-login_panel [data-testid='stForm']{{width:100%;}}
.st-key-login_panel [data-testid='stForm']{{padding:0!important;border:0!important;background:transparent!important;}}
.st-key-login_panel [role='tablist']{{display:flex;width:100%;}}
.st-key-login_panel [role='tab']{{flex:1;justify-content:center;padding:10px 12px;font-size:15px;}}
.st-key-login_panel [role='tab'][aria-selected='true']{{color:#0E8C92!important;}}
.st-key-login_panel [data-testid='stTextInput'] input{{
  width:100%;height:44px;min-height:44px;box-sizing:border-box;background:#FFFFFF!important;
  border:1px solid #D6DFE4!important;border-radius:10px!important;color:#16263D!important;padding:0 12px;}}
.st-key-login_panel [data-testid='stTextInput'] input::placeholder{{color:#526176!important;}}
.st-key-login_panel [data-testid='stTextInput'] button{{
  background:transparent!important;border:0!important;color:#526176!important;}}
.st-key-login_panel [class*='st-key-FormSubmitter-']{{width:100%!important;}}
.st-key-login_panel [data-testid='stFormSubmitButton']{{width:100%;}}
.st-key-login_panel [data-testid='stFormSubmitButton'] button{{
  width:100%;min-height:44px;border:0!important;border-radius:10px;background:#0E8C92!important;
  color:#FFFFFF!important;font-weight:600;}}
div[data-testid='stAlert']{{background:{t['card']}!important;border:1px solid {t['border']};border-radius:6px;}}
div[data-testid='stAlert'] p,div[data-testid='stAlert'] span{{color:{t['text']}!important;}}
div[data-testid='stProgress'] div[role='progressbar']{{height:8px;border-radius:6px;background:#DCE7E4!important;}}
div[data-testid='stProgress'] div[role='progressbar']>div{{background:{t['accent']}!important;border-radius:6px;}}
.st-key-nav_overview,.st-key-nav_face,.st-key-nav_analytics,.st-key-nav_chat,.st-key-nav_history,.st-key-nav_profile{{width:100%;margin:2px 0;}}
.st-key-nav_overview button[data-testid^='stBaseButton'],
.st-key-nav_face button[data-testid^='stBaseButton'],
.st-key-nav_analytics button[data-testid^='stBaseButton'],
.st-key-nav_chat button[data-testid^='stBaseButton'],
.st-key-nav_history button[data-testid^='stBaseButton'],.st-key-nav_profile button[data-testid^='stBaseButton']{{
  width:100%;height:44px;min-height:44px;display:flex;align-items:center;justify-content:flex-start;
  gap:6px;padding:0 12px;border-radius:8px;text-align:left;}}
.st-key-nav_overview button[data-testid^='stBaseButton']>div,
.st-key-nav_face button[data-testid^='stBaseButton']>div,
.st-key-nav_analytics button[data-testid^='stBaseButton']>div,
.st-key-nav_chat button[data-testid^='stBaseButton']>div,
.st-key-nav_history button[data-testid^='stBaseButton']>div,.st-key-nav_profile button[data-testid^='stBaseButton']>div{{
  width:100%;display:flex;align-items:center;justify-content:flex-start;gap:6px;}}
.st-key-nav_overview button[data-testid='stBaseButton-secondary'],
.st-key-nav_face button[data-testid='stBaseButton-secondary'],
.st-key-nav_analytics button[data-testid='stBaseButton-secondary'],
.st-key-nav_chat button[data-testid='stBaseButton-secondary'],
.st-key-nav_history button[data-testid='stBaseButton-secondary'],.st-key-nav_profile button[data-testid='stBaseButton-secondary']{{
  color:#C9D9D7!important;background:transparent!important;border:0!important;font-weight:400;}}
.st-key-nav_overview button[data-testid='stBaseButton-secondary'] span,
.st-key-nav_overview button[data-testid='stBaseButton-secondary'] [data-testid='stIconMaterial'],
.st-key-nav_face button[data-testid='stBaseButton-secondary'] span,
.st-key-nav_face button[data-testid='stBaseButton-secondary'] [data-testid='stIconMaterial'],
.st-key-nav_analytics button[data-testid='stBaseButton-secondary'] span,
.st-key-nav_analytics button[data-testid='stBaseButton-secondary'] [data-testid='stIconMaterial'],
.st-key-nav_chat button[data-testid='stBaseButton-secondary'] span,
.st-key-nav_chat button[data-testid='stBaseButton-secondary'] [data-testid='stIconMaterial'],
.st-key-nav_history button[data-testid='stBaseButton-secondary'] span,.st-key-nav_profile button[data-testid='stBaseButton-secondary'] span,
.st-key-nav_history button[data-testid='stBaseButton-secondary'] [data-testid='stIconMaterial'],.st-key-nav_profile button[data-testid='stBaseButton-secondary'] [data-testid='stIconMaterial']{{
  color:#C9D9D7!important;}}
.st-key-nav_overview button[data-testid='stBaseButton-secondary']:hover,
.st-key-nav_face button[data-testid='stBaseButton-secondary']:hover,
.st-key-nav_analytics button[data-testid='stBaseButton-secondary']:hover,
.st-key-nav_chat button[data-testid='stBaseButton-secondary']:hover,
.st-key-nav_history button[data-testid='stBaseButton-secondary']:hover,.st-key-nav_profile button[data-testid='stBaseButton-secondary']:hover{{
  background:rgba(255,255,255,.08)!important;}}
.st-key-nav_overview button[data-testid='stBaseButton-primary'],
.st-key-nav_face button[data-testid='stBaseButton-primary'],
.st-key-nav_analytics button[data-testid='stBaseButton-primary'],
.st-key-nav_chat button[data-testid='stBaseButton-primary'],
.st-key-nav_history button[data-testid='stBaseButton-primary'],.st-key-nav_profile button[data-testid='stBaseButton-primary']{{
  color:#FFFFFF!important;background:rgba(255,255,255,.18)!important;border:0!important;font-weight:600;
  box-shadow:inset 3px 0 #FFFFFF;border-radius:0 8px 8px 0;}}
.st-key-nav_overview button[data-testid='stBaseButton-primary'] span,
.st-key-nav_overview button[data-testid='stBaseButton-primary'] [data-testid='stIconMaterial'],
.st-key-nav_face button[data-testid='stBaseButton-primary'] span,
.st-key-nav_face button[data-testid='stBaseButton-primary'] [data-testid='stIconMaterial'],
.st-key-nav_analytics button[data-testid='stBaseButton-primary'] span,
.st-key-nav_analytics button[data-testid='stBaseButton-primary'] [data-testid='stIconMaterial'],
.st-key-nav_chat button[data-testid='stBaseButton-primary'] span,
.st-key-nav_chat button[data-testid='stBaseButton-primary'] [data-testid='stIconMaterial'],
.st-key-nav_history button[data-testid='stBaseButton-primary'] span,.st-key-nav_profile button[data-testid='stBaseButton-primary'] span,
.st-key-nav_history button[data-testid='stBaseButton-primary'] [data-testid='stIconMaterial'],.st-key-nav_profile button[data-testid='stBaseButton-primary'] [data-testid='stIconMaterial']{{
  color:#FFFFFF!important;}}
.st-key-nav_overview button[data-testid^='stBaseButton']:focus-visible,
.st-key-nav_face button[data-testid^='stBaseButton']:focus-visible,
.st-key-nav_analytics button[data-testid^='stBaseButton']:focus-visible,
.st-key-nav_chat button[data-testid^='stBaseButton']:focus-visible,
.st-key-nav_history button[data-testid^='stBaseButton']:focus-visible,.st-key-nav_profile button[data-testid^='stBaseButton']:focus-visible{{
  outline:2px solid #F2F7F6!important;outline-offset:2px!important;}}
.st-key-nav_overview [data-testid='stIconMaterial'],
.st-key-nav_face [data-testid='stIconMaterial'],
.st-key-nav_analytics [data-testid='stIconMaterial'],
.st-key-nav_chat [data-testid='stIconMaterial']{{font-size:20px;}}
.st-key-nav_history [data-testid='stIconMaterial']{{font-size:20px;}}
.st-key-nav_profile [data-testid='stIconMaterial']{{font-size:20px;}}
.st-key-chat_float{{
  position:fixed;right:24px;bottom:24px;z-index:10000;width:360px;max-width:calc(100vw - 48px);
  height:min(520px,calc(100vh - 120px));max-height:min(520px,calc(100vh - 120px));
  display:flex;flex-direction:column;overflow:hidden;background:#FFFFFF!important;
  border:1px solid #E3E8E8;border-radius:14px;box-shadow:0 12px 40px rgba(22,38,61,.24);
  box-sizing:border-box;padding:0!important;gap:0!important;}}
.st-key-chat_float:has(.st-key-chat_launcher){{
  width:58px;height:58px;max-width:58px;max-height:58px;overflow:visible;
  background:transparent!important;border:0;box-shadow:none;}}
.st-key-chat_float .st-key-chat_launcher,
.st-key-chat_float .st-key-chat_close{{width:auto;}}
.st-key-chat_float .st-key-chat_launcher button{{
  position:fixed;right:24px;bottom:24px;z-index:10001;width:58px;height:58px;min-height:58px;
  border:0!important;border-radius:50%!important;background:#0E8C92!important;color:#FFFFFF!important;
  box-shadow:0 8px 24px rgba(14,140,146,.35);}}
.st-key-chat_float .st-key-chat_launcher button span,
.st-key-chat_float .st-key-chat_launcher button [data-testid='stIconMaterial']{{color:#FFFFFF!important;}}
.st-key-chat_float .st-key-chat_header{{
  flex:0 0 auto;background:#0E8C92!important;padding:12px 16px;border-radius:13px 13px 0 0;}}
.st-key-chat_float>[data-testid='stLayoutWrapper']:has(.st-key-chat_messages){{
  flex:1 1 0!important;min-height:0;overflow:hidden;}}
.st-key-chat_float>[data-testid='stLayoutWrapper']:has(.st-key-chat_header),
.st-key-chat_float>[data-testid='stLayoutWrapper']:has(.st-key-chat_chips),
.st-key-chat_float>[data-testid='stLayoutWrapper']:has(.st-key-chat_controls){{
  flex:0 0 auto!important;}}
.st-key-chat_float .st-key-chat_header p,
.st-key-chat_float .st-key-chat_header p *,
.st-key-chat_float .st-key-chat_header span,
.st-key-chat_float .st-key-chat_header [data-testid='stIconMaterial']{{color:#FFFFFF!important;}}
.st-key-chat_float .st-key-chat_header p{{margin:0;}}
.st-key-chat_float .st-key-chat_header button{{
  background:transparent!important;border:0!important;color:#FFFFFF!important;min-height:36px;}}
.st-key-chat_float .st-key-chat_messages{{
  height:100%;min-height:0;overflow-y:auto;padding:12px 14px;}}
.st-key-chat_float .st-key-chat_chips{{flex:0 0 auto;padding:4px 12px;}}
.st-key-chat_float .st-key-chat_chips button{{
  width:100%;height:auto;min-height:34px;padding:6px 8px;white-space:normal;overflow-wrap:anywhere;
  line-height:1.15;background:#FFFFFF!important;border:1px solid #D6DFE4!important;color:#16263D!important;}}
.st-key-chat_float .st-key-chat_chips button *{{white-space:normal!important;overflow-wrap:anywhere;}}
.st-key-chat_float .st-key-chat_controls{{flex:0 0 auto;padding:8px 12px 12px;}}
.st-key-chat_float .st-key-chat_controls [data-testid='stForm']{{
  width:100%;padding:0!important;border:0!important;background:transparent!important;box-shadow:none!important;}}
.st-key-chat_float .st-key-chat_controls [data-testid='stHorizontalBlock']{{align-items:center;gap:8px;}}
.st-key-chat_float .st-key-chat_controls [data-testid='stTextInput'] input{{
  width:100%;height:42px;min-height:42px;box-sizing:border-box;background:#FFFFFF!important;
  border:1px solid #D6DFE4!important;border-radius:24px!important;color:#16263D!important;padding:0 14px;}}
.st-key-chat_float .st-key-chat_controls [class*='st-key-FormSubmitter-']{{width:42px!important;flex:0 0 42px!important;}}
.st-key-chat_float .st-key-chat_controls [data-testid='stFormSubmitButton'] button{{
  width:42px;height:42px;min-height:42px;min-width:42px;border-radius:50%!important;
  background:#0E8C92!important;border:0!important;color:#FFFFFF!important;padding:0;}}
.st-key-chat_float .st-key-chat_controls [data-testid='stFormSubmitButton'] button span,
.st-key-chat_float .st-key-chat_controls [data-testid='stFormSubmitButton'] button svg{{
  color:#FFFFFF!important;fill:#FFFFFF!important;}}
.st-key-overview_page .st-key-kpi_total_scans,
.st-key-overview_page .st-key-kpi_faces_detected,
.st-key-overview_page .st-key-kpi_pinned,
.st-key-overview_page .st-key-kpi_archived{{
  min-height:108px;display:flex;align-items:center;box-sizing:border-box;
  background:#FFFFFF!important;border:1px solid #E3E8E8;border-radius:12px;}}
.st-key-overview_page [class*='st-key-kpi_'] [data-testid='stVerticalBlock']{{
  width:100%;display:flex;flex-direction:row;align-items:center;gap:12px;}}
.st-key-overview_page [class*='st-key-kpi_'] [data-testid='stMarkdownContainer']{{
  font-size:1.55rem;font-weight:700;line-height:1;}}
.st-key-overview_page [class*='st-key-kpi_'] [data-testid='stCaptionContainer']{{
  white-space:nowrap;margin-left:auto;}}
.st-key-overview_page .st-key-age_chart_card,
.st-key-overview_page .st-key-gender_chart_card{{
  height:410px!important;min-height:410px!important;box-sizing:border-box;
  background:#FFFFFF!important;border:1px solid #E3E8E8;border-radius:12px;}}
.st-key-overview_page .st-key-age_chart_card [data-testid='stVegaLiteChart'],
.st-key-overview_page .st-key-gender_chart_card [data-testid='stVegaLiteChart']{{
  background:#FFFFFF!important;}}
.st-key-overview_page [class*='st-key-scanrow_']{{
  min-height:80px;padding:6px 12px;background:#FFFFFF!important;border:1px solid #E3E8E8;
  border-radius:12px;}}
.st-key-overview_page [class*='st-key-scanrow_'] [data-testid='stVerticalBlockBorderWrapper']{{
  min-height:80px;padding:6px 12px;background:#FFFFFF!important;}}
.st-key-overview_page [class*='st-key-scanrow_'] [data-testid='stImage']{{
  width:56px;min-width:56px;}}
.st-key-overview_page [class*='st-key-scanrow_'] [data-testid='stImage'] img{{
  width:56px!important;height:56px!important;object-fit:cover!important;border-radius:10px!important;}}
.st-key-overview_page [class*='st-key-scanrow_'] [data-testid='stCaptionContainer']{{margin-top:0;}}
.life-stage{{background:#E4F4F2;border-radius:999px;color:#0A6F77!important;display:inline-block;
  font-size:.75rem;font-weight:600;margin-left:8px;padding:3px 9px;}}
.age-suggestion{{background:#E3F3F1;border-left:4px solid #0E8C92;border-radius:12px;
  color:#16263D;padding:16px 18px;margin:12px 0;}}
[data-testid='stSidebarCollapseButton'],[data-testid='stSidebarCollapseButton'] *{{
  visibility:visible!important;opacity:1!important;background:transparent!important;border:0!important;
  box-shadow:none!important;}}
button[data-testid='stSidebarCollapseButton'],[data-testid='stSidebarCollapseButton'] button{{
  visibility:visible!important;opacity:1!important;display:flex!important;pointer-events:auto!important;
  background:transparent!important;border:0!important;box-shadow:none!important;color:#F2F7F6!important;}}
button[data-testid='stSidebarCollapseButton']:hover,[data-testid='stSidebarCollapseButton'] button:hover{{
  background:rgba(255,255,255,.1)!important;}}
[data-testid='stSidebarCollapseButton'] [data-testid='stIconMaterial'],
[data-testid='stSidebarCollapseButton'] svg{{color:#F2F7F6!important;fill:#F2F7F6!important;stroke:#F2F7F6!important;}}
[data-testid='stSidebarCollapsedControl'],[data-testid='stSidebarExpandButton'],
button[data-testid='stSidebarCollapsedControl'],button[data-testid='stSidebarExpandButton']{{
  visibility:visible!important;opacity:1!important;display:flex!important;pointer-events:auto!important;
  background:#FFFFFF!important;border:1px solid #CFE0DB!important;color:#12343B!important;}}
[data-testid='stSidebarCollapsedControl'] svg,[data-testid='stSidebarExpandButton'] svg{{
  color:#12343B!important;fill:#12343B!important;stroke:#12343B!important;}}
[data-testid='stSidebarCollapsedControl'] [data-testid='stIconMaterial'],
[data-testid='stSidebarExpandButton'] [data-testid='stIconMaterial']{{color:#12343B!important;}}
div[data-testid='stCameraInput'],div[data-testid='stFileUploader']{{max-width:560px;}}
.swatch-list{{display:grid;grid-template-columns:repeat(auto-fit,minmax(72px,1fr));gap:8px;}}
.swatch-item{{min-width:0;text-align:center;font-size:12px;}}
.swatch-sample{{display:block;width:46px;height:46px;border-radius:50%;border:1px solid #CFE0DB;margin:0 auto 4px;}}
div[data-testid='stChatMessage']{{background:{t['card']};border:1px solid {t['border']};border-radius:6px;padding:12px;}}
div[data-testid='stChatMessage'] p,div[data-testid='stChatMessage'] span{{color:{t['text']}!important;}}
div[data-testid='stChatMessage'] table{{width:100%;border-collapse:collapse;background:{t['card']};color:{t['text']};}}
div[data-testid='stChatMessage'] th,div[data-testid='stChatMessage'] td{{padding:8px 10px;border:1px solid {t['border']};color:{t['text']}!important;}}
div[data-testid='stChatMessage'] th{{background:#EFF4F3;}}
div[data-testid='stBottom']{{background:{t['bg']}!important;border-top:0;}}
div[data-testid='stBottomBlockContainer']{{max-width:1120px;margin:0 auto;padding-top:16px!important;padding-bottom:16px!important;}}
div[data-testid='stChatInput']{{background:#FFFFFF!important;border:1px solid #CFE0DB!important;border-radius:14px!important;
  padding:0 8px 0 0!important;box-shadow:none!important;outline:none!important;width:100%;}}
div[data-testid='stChatInput']:focus-within{{border-color:{t['accent']}!important;box-shadow:0 0 0 2px rgba(15,118,110,.2)!important;}}
div[data-testid='stChatInput'] div,div[data-testid='stChatInput'] textarea{{
  background:transparent!important;border:0!important;outline:none!important;box-shadow:none!important;}}
div[data-testid='stChatInput'] textarea{{color:{t['text']}!important;padding-left:16px!important;}}
div[data-testid='stChatInput'] button{{width:36px!important;height:36px!important;min-width:36px!important;flex:0 0 36px;
  align-self:center;display:flex;align-items:center;justify-content:center;padding:0!important;margin:0;
  background:{t['accent']}!important;border:0!important;border-radius:50%!important;outline:none!important;box-shadow:none!important;}}
div[data-testid='stChatInput'] button:focus,div[data-testid='stChatInput'] button:focus-visible{{
  outline:none!important;box-shadow:none!important;}}
div[data-testid='stChatInput'] button svg{{width:18px;height:18px;color:#FFFFFF!important;fill:none!important;
  stroke:#FFFFFF!important;border:0!important;outline:none!important;box-shadow:none!important;background:transparent!important;}}
div[data-testid='stVegaLiteChart']{{background:#FFFFFF;}}
div[data-testid='stVegaLiteChart'] svg text{{fill:{t['text']}!important;}}
div[data-testid='stStatusWidget']{{pointer-events:none;}}
div[data-testid='stStatusWidget']>*{{visibility:hidden;}}
div[data-testid='stStatusWidget']::after{{content:'···';position:fixed;top:10px;right:20px;z-index:10000;
  color:{t['accent']};font-size:24px;font-weight:700;letter-spacing:4px;
  opacity:0;animation:status-dots 1.2s ease-in-out .4s infinite both;}}
@keyframes status-dots{{0%{{opacity:0;}}50%{{opacity:1;}}100%{{opacity:.35;}}}}
@media(max-width:700px){{
  .block-container{{padding-left:1rem;padding-right:1rem;}}
  .st-key-chat_float{{right:24px;bottom:24px;width:calc(100vw - 48px);max-width:calc(100vw - 48px);}}
  .st-key-chat_float .st-key-chat_launcher button{{right:24px;bottom:24px;}}
  .st-key-chat_float [data-testid='stHorizontalBlock']{{flex-wrap:nowrap!important;}}
  .st-key-chat_float [data-testid='stHorizontalBlock']>div[data-testid='stColumn']{{
    min-width:0!important;flex:1 1 0;}}
  .st-key-login_panel{{padding:24px;min-height:calc(100vh - 32px);}}
  div[data-testid='stHorizontalBlock']{{flex-wrap:wrap;}}
  div[data-testid='stHorizontalBlock']>div[data-testid='stColumn']{{min-width:100%!important;flex:1 1 100%;}}
  .brand{{align-items:flex-start;flex-direction:column;gap:2px;}}
}}
</style>"""

def apply_theme(name):
    # st.html applies <style> directly; fall back to markdown on very old Streamlit versions
    if hasattr(st, "html"):
        st.html(css(name))
    else:
        st.markdown(css(name), unsafe_allow_html=True)