import os, zipfile, shutil
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.filechooser import FileChooserListView
from kivy.uix.popup import Popup
import UnityPy

class MLBBConverterApp(App):
    def build(self):
        self.android_zip = ""
        self.ios_zip = ""

        layout = BoxLayout(orientation="vertical", padding=30, spacing=20)
        self.status = Label(text="Put .zip files in On My iPhone > MLBBConverter\nthen tap below to pick them", size_hint=(1, 0.25), halign="center")

        btn_a = Button(text="1. Pick Android Script (.zip)", size_hint=(1, 0.2))
        btn_a.bind(on_release=lambda x: self.pick_file("android"))

        btn_i = Button(text="2. Pick Original iOS Assets (.zip)", size_hint=(1, 0.2))
        btn_i.bind(on_release=lambda x: self.pick_file("ios"))

        btn_go = Button(text="Convert to iOS .zip", background_color=(0.04, 0.52, 1, 1), size_hint=(1, 0.25))
        btn_go.bind(on_release=self.convert)

        layout.add_widget(self.status)
        layout.add_widget(btn_a)
        layout.add_widget(btn_i)
        layout.add_widget(btn_go)
        return layout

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
