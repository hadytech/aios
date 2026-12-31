import sys,glob
p=glob.glob("/build2/gnome-control-center-*/panels/system/about/cc-about-page.ui")[0]
s=open(p,encoding="utf8").read()
marker="""              </object>
            </child>

            <child>
              <object class="AdwPreferencesGroup">

                <!-- Device name -->"""
assert marker in s
def link(icon,name,url):
    return f"""                <child>
                  <object class="AdwActionRow">
                    <property name="title">{name}</property>
                    <property name="subtitle">@orqoyinTM</property>
                    <child type="prefix"><object class="GtkImage"><property name="icon-name">{icon}</property><property name="pixel-size">36</property></object></child>
                    <child type="suffix"><object class="GtkLinkButton"><property name="uri">{url}</property><property name="label">{url.replace("https://","")}</property><property name="valign">center</property></object></child>
                  </object>
                </child>
"""
def card(icon,name,num,holder):
    return f"""                <child>
                  <object class="AdwActionRow">
                    <property name="title">{name}  ·  {holder}</property>
                    <property name="subtitle">{num}</property>
                    <property name="subtitle-selectable">True</property>
                    <child type="prefix"><object class="GtkImage"><property name="icon-name">{icon}</property><property name="pixel-size">56</property></object></child>
                    <style><class name="property"/></style>
                  </object>
                </child>
"""
new=f"""              </object>
            </child>

            <child>
              <object class="AdwPreferencesGroup">
                <child>
                  <object class="GtkLabel">
                    <property name="label">AIOS - Orqoyin Computer Operating System with primitive offline AI</property>
                    <property name="wrap">True</property>
                    <property name="justify">center</property>
                    <property name="margin-bottom">6</property>
                    <style><class name="title-4"/></style>
                  </object>
                </child>
              </object>
            </child>

            <child>
              <object class="AdwPreferencesGroup">
                <property name="title">@orqoyinTM</property>
{link("aios-social-telegram","Telegram","https://t.me/orqoyinTM")}{link("aios-social-instagram","Instagram","https://instagram.com/orqoyinTM")}{link("aios-social-youtube","YouTube","https://youtube.com/@orqoyinTM")}{link("aios-social-x","X","https://x.com/orqoyinTM")}              </object>
            </child>

            <child>
              <object class="AdwPreferencesGroup">
                <property name="title">Support us</property>
{card("aios-card-visa","Visa","4466 1369 5181 9771","K.A.")}{card("aios-card-uzcard","Uzcard","5614 6814 3408 6314","A.H.")}              </object>
            </child>

            <child>
              <object class="AdwPreferencesGroup">

                <!-- Device name -->"""
s=s.replace(marker,new,1)
open(p,"w",encoding="utf8").write(s)
print("patched")
