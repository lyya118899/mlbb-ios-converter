import os, json, zipfile, shutil, urllib.request
from datetime import datetime
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.filechooser import FileChooserListView
from kivy.uix.popup import Popup
import UnityPy

# ដាក់ Link Raw នៃឯកសារ keys.json របស់អ្នកនៅទីនេះ (ឧ. https://githubusercontent.com)
KEYS_URL = "https://githubusercontent.com"

class MLBBConverterApp(App):
    def build(self):
        self.key_file = os.path.join(self.user_data_dir, "saved_key.txt")
        self.root_box = BoxLayout(orientation="vertical", padding=30, spacing=20)
        
        # ពិនិត្យមើលថាតើធ្លាប់បានបញ្ចូល Key ហើយឬនៅ
        saved_key = ""
        if os.path.exists(self.key_file):
            with open(self.key_file, "r") as f:
                saved_key = f.read().strip()
                
        if saved_key and self.verify_key(saved_key)[0]:
            self.show_converter_ui()
        else:
            self.show_login_ui()
            
        return self.root_box

    def verify_key(self, user_key):
        try:
            req = urllib.request.urlopen(KEYS_URL, timeout=10)
            keys_data = json.loads(req.read().decode("utf-8"))
            if user_key not in keys_data:
                return False, "Key មិនត្រឹមត្រូវទេ (Invalid Key)!"
            
            exp_date = datetime.strptime(keys_data[user_key], "%Y-%m-%d")
            if datetime.now() > exp_date:
                return False, f"Key ផុតកំណត់ហើយ ({keys_data[user_key]})!"
                
            return True, f"សុពលភាពដល់៖ {keys_data[user_key]}"
        except Exception as e:
            return False, "មិនអាចភ្ជាប់អ៊ីនធឺណិតដើម្បីឆែក Key បានទេ!"

    def show_login_ui(self):
        self.root_box.clear_widgets()
        self.login_status = Label(text="សូមបញ្ចូល License Key ដើម្បីប្រើប្រាស់ App", size_hint=(1, 0.25), halign="center")
        self.key_input = TextInput(hint_text="បញ្ចូល Key នៅទីនេះ...", multiline=False, size_hint=(1, 0.15), font_size=18)
        btn_check = Button(text="Activate License", background_color=(0.04, 0.52, 1, 1), size_hint=(1, 0.2))
        btn_check.bind(on_release=self.on_activate)

        self.root_box.add_widget(self.login_status)
        self.root_box.add_widget(self.key_input)
        self.root_box.add_widget(btn_check)

    def on_activate(self, inst):
        entered = self.key_input.text.strip()
        if not entered:
            self.login_status.text = "សូមវាយបញ្ចូល Key ជាមុនសិន!"
            return
        self.login_status.text = "កំពុងផ្ទៀងផ្ទាត់ Key..."
        valid, msg = self.verify_key(entered)
        if valid:
            with open(self.key_file, "w") as f:
                f.write(entered)
            self.show_converter_ui()
        else:
            self.login_status.text = msg

    def show_converter_ui(self):
        self.root_box.clear_widgets()
        self.android_zip = ""
        self.ios_zip = ""

        self.status = Label(text="Put .zip files in On My iPhone > MLBBConverter\nthen tap below to pick them", size_hint=(1, 0.25), halign="center")
        btn_a = Button(text="1. Pick Android Script (.zip)", size_hint=(1, 0.2))
        btn_a.bind(on_release=lambda x: self.pick_file("android"))

        btn_i = Button(text="2. Pick Original iOS Assets (.zip)", size_hint=(1, 0.2))
        btn_i.bind(on_release=lambda x: self.pick_file("ios"))

        btn_go = Button(text="Convert to iOS .zip", background_color=(0.04, 0.52, 1, 1), size_hint=(1, 0.25))
        btn_go.bind(on_release=self.convert)

        self.root_box.add_widget(self.status)
        self.root_box.add_widget(btn_a)
        self.root_box.add_widget(btn_i)
        self.root_box.add_widget(btn_go)

    def pick_file(self, mode):
        start_dir = os.path.expanduser("~/Documents")
        os.makedirs(start_dir, exist_ok=True)
        chooser = FileChooserListView(path=start_dir, filters=["*.zip"])
        popup = Popup(title=f"Select {mode.upper()} .zip", content=chooser, size_hint=(0.95, 0.85))

        def selected(inst, sel, touch):
            if sel:
                if mode == "android":
                    self.android_zip = sel[0]
                else:
                    self.ios_zip = sel[0]
                self.status.text = f"Android: {os.path.basename(self.android_zip)}\niOS: {os.path.basename(self.ios_zip)}"
                popup.dismiss()

        chooser.bind(on_submit=selected)
        popup.open()

    def convert(self, inst):
        if not self.android_zip or not self.ios_zip:
            self.status.text = "Please select both .zip files first!"
            return

        self.status.text = "Converting... please wait."
        work = os.path.join(self.user_data_dir, "work")
        shutil.rmtree(work, ignore_errors=True)
        os.makedirs(f"{work}/android", exist_ok=True)
        os.makedirs(f"{work}/ios", exist_ok=True)
        os.makedirs(f"{work}/out", exist_ok=True)

        try:
            with zipfile.ZipFile(self.android_zip, "r") as z:
                z.extractall(f"{work}/android")
            with zipfile.ZipFile(self.ios_zip, "r") as z:
                z.extractall(f"{work}/ios")

            ios_map = {
                f: os.path.join(r, f)
                for r, _, fs in os.walk(f"{work}/ios")
                for f in fs if f.endswith(".unity3d")
            }

            count = 0
            for r, _, fs in os.walk(f"{work}/android"):
                for f in fs:
                    if f.endswith(".unity3d") and f in ios_map:
                        a_env = UnityPy.load(os.path.join(r, f))
                        tex = {o.read().m_Name: o.read().image for o in a_env.objects if o.type.name == "Texture2D"}
                        i_env = UnityPy.load(ios_map[f])
                        for o in i_env.objects:
                            if o.type.name == "Texture2D":
                                d = o.read()
                                if d.m_Name in tex:
                                    d.image = tex[d.m_Name]
                                    d.save()
                        out_p = os.path.join(f"{work}/out", os.path.relpath(os.path.join(r, f), f"{work}/android"))
                        os.makedirs(os.path.dirname(out_p), exist_ok=True)
                        with open(out_p, "wb") as out_f:
                            out_f.write(i_env.file.save(packer="lz4"))
                        count += 1

            docs = os.path.expanduser("~/Documents")
            os.makedirs(docs, exist_ok=True)
            out_zip = os.path.join(docs, "iOS_Converted_Script")
            shutil.make_archive(out_zip, "zip", f"{work}/out")
            shutil.rmtree(work, ignore_errors=True)
            self.status.text = f"Done! Converted {count} files.\nCheck On My iPhone > MLBBConverter > iOS_Converted_Script.zip"
        except Exception as e:
            self.status.text = f"Error: {str(e)}"

if __name__ == "__main__":
    MLBBConverterApp().run()
