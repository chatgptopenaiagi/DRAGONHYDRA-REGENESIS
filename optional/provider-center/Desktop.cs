using System;
using System.ComponentModel;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Linq;
using System.Security.Principal;
using System.Threading;
using System.Windows.Forms;

namespace Regenesis.Center {
internal sealed class KeyInput : TextBox {
    protected override void WndProc(ref Message message) {
        const int Copy=0x301,Cut=0x300;
        if(message.Msg==Copy || message.Msg==Cut) return;
        base.WndProc(ref message);
    }
}
internal class CenterForm : Form {
    readonly Center center;
    internal readonly ListBox Selector=new ListBox();
    internal readonly TextBox Entry=new KeyInput();
    internal readonly CheckBox Reveal=new CheckBox();
    internal readonly Button SaveKey=new Button(), RemoveKey=new Button(), TestKey=new Button();
    internal readonly Label NameLabel=new Label(), StatusLabel=new Label(), ClockLabel=new Label();
    readonly Label capability=new Label(), account=new Label(), checkNote=new Label(), feedback=new Label();
    internal readonly Button[] Links=new Button[5];
    readonly Func<string,bool> confirm;
    readonly Action<Provider,string> open;
    Provider active;
    internal static void OpenEdge(Provider p,string url) {
        if(!Catalog.ValidLink(p,url)) throw new ArgumentException();
        foreach(string root in new[]{Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86),Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles)}) {
            string exe=Path.Combine(root,@"Microsoft\Edge\Application\msedge.exe");
            if(File.Exists(exe)) {
                Process.Start(new ProcessStartInfo(exe,"\""+url+"\"") {UseShellExecute=false});return;
            }
        }
        throw new FileNotFoundException();
    }
    static Label Caption(string text) { return new Label {Text=text,AutoSize=true,Margin=new Padding(0,8,4,3)}; }
    static void LabelRow(TableLayoutPanel body,Control item,int row) {
        item.AutoSize=true;item.Margin=new Padding(0,5,4,5);body.Controls.Add(item,0,row);
        body.SetColumnSpan(item,2);
    }
    static Button ButtonText(Button b,string text,string accessible) {
        b.Text=text;b.AccessibleName=accessible;b.AutoSize=true;b.MinimumSize=new Size(90,31);return b;
    }
    internal CenterForm(Center service,Func<string,bool> confirmation,Action<Provider,string> launch) {
        center=service;confirm=confirmation;open=launch;
        Text="DRAGONHYDRA REGENESIS • API Key Management Center";
        AccessibleName="API Key Management Center";AutoScaleMode=AutoScaleMode.Font;
        Font=new Font("Segoe UI",10);MinimumSize=new Size(810,640);ClientSize=new Size(980,650);
        StartPosition=FormStartPosition.CenterScreen;
        var layout=new TableLayoutPanel {Dock=DockStyle.Fill,ColumnCount=2,RowCount=1,Padding=new Padding(16)};
        layout.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute,238));layout.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,100));
        Controls.Add(layout);
        var nav=new TableLayoutPanel {Dock=DockStyle.Fill,ColumnCount=1,RowCount=2,Padding=new Padding(0,0,14,0)};
        nav.RowStyles.Add(new RowStyle(SizeType.AutoSize));nav.RowStyles.Add(new RowStyle(SizeType.Percent,100));
        nav.Controls.Add(Caption("&Providers"),0,0); Selector.AccessibleName="Provider cards";Selector.Dock=DockStyle.Fill;
        Selector.IntegralHeight=false;Selector.ItemHeight=25;nav.Controls.Add(Selector,0,1);layout.Controls.Add(nav,0,0);
        var host=new Panel {Dock=DockStyle.Fill,AutoScroll=true,Padding=new Padding(8,0,4,8)};
        layout.Controls.Add(host,1,0);
        var body=new TableLayoutPanel {Dock=DockStyle.Top,AutoSize=true,AutoSizeMode=AutoSizeMode.GrowAndShrink,ColumnCount=2};
        body.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,100));body.ColumnStyles.Add(new ColumnStyle(SizeType.AutoSize));
        host.Controls.Add(body);
        foreach(var label in new[]{capability,account,checkNote,feedback}) label.MaximumSize=new Size(600,0);
        host.Resize+=delegate { foreach(var label in new[]{capability,account,checkNote,feedback}) label.MaximumSize=new Size(Math.Max(340,host.ClientSize.Width-30),0); };
        NameLabel.Font=new Font(Font.FontFamily,18,FontStyle.Bold);
        LabelRow(body,NameLabel,0);LabelRow(body,capability,1);LabelRow(body,account,2);
        var navLinks=new FlowLayoutPanel {AutoSize=true,Dock=DockStyle.Fill,WrapContents=true,Margin=new Padding(0,3,0,8)};
        string[] labels={"Website","Key management","Documentation","Usage / limits","Pricing"};
        for(int i=0;i<5;i++) {
            int idx=i;var link=ButtonText(new Button(),labels[i],labels[i]);
            link.FlatStyle=FlatStyle.System;link.Click+=delegate { Guard(delegate {open(active,active.Links[idx]);feedback.Text="Opened in Microsoft Edge.";}); };
            Links[i]=link;navLinks.Controls.Add(link);
        }
        body.Controls.Add(navLinks,0,3);body.SetColumnSpan(navLinks,2);
        LabelRow(body,Caption("&New or replacement API key"),4);
        Entry.UseSystemPasswordChar=true;Entry.AccessibleName="New or replacement API key";Entry.MaxLength=512;Entry.Dock=DockStyle.Fill;
        Entry.ShortcutsEnabled=true;Entry.AllowDrop=false;
        body.Controls.Add(Entry,0,5);
        Reveal.Text="Sho&w";Reveal.AutoSize=true;Reveal.AccessibleName="Show newly entered key";
        Reveal.CheckedChanged+=delegate {Entry.UseSystemPasswordChar=!Reveal.Checked;};
        body.Controls.Add(Reveal,1,5);
        var keyActions=new FlowLayoutPanel {AutoSize=true,Dock=DockStyle.Fill,Margin=new Padding(0,4,0,6)};
        keyActions.Controls.Add(ButtonText(SaveKey,"&Save / replace","Save or replace this provider key"));
        keyActions.Controls.Add(ButtonText(RemoveKey,"&Remove","Remove this provider key"));
        body.Controls.Add(keyActions,0,6);body.SetColumnSpan(keyActions,2);
        SaveKey.Click+=delegate { Guard(delegate {string input=Entry.Text;ClearEntry();center.Save(active,input);RefreshStatus();feedback.Text="Saved for "+active.Name+" in Windows Credential Manager.";}); };
        RemoveKey.Click+=delegate { if(confirm("Remove the saved key for "+active.Name+" from this app?")) Guard(delegate{ClearEntry();center.Remove(active);RefreshStatus();feedback.Text="Removed for "+active.Name+".";}); };
        LabelRow(body,StatusLabel,7);LabelRow(body,ClockLabel,8);LabelRow(body,checkNote,9);
        body.Controls.Add(ButtonText(TestKey,"&Test connection","Test this provider connection"),0,10);
        TestKey.Click+=delegate {
            if(!active.CanCheck) return;
            if(!confirm("Send this provider's saved key in a header to "+StatusTransport.Address+" to verify account status? The provider exempts this endpoint from daily quota.")) return;
            Guard(delegate {UseWaitCursor=true;try {Display(center.OnUserCheck(active,true));feedback.Text="Check complete.";}finally {UseWaitCursor=false;}});
        };
        feedback.AccessibleRole=AccessibleRole.StatusBar;LabelRow(body,feedback,11);
        Selector.SelectedIndexChanged+=delegate {SelectCard();};
        Selector.Items.AddRange(Catalog.All);Selector.SelectedIndex=0;
        Deactivate+=delegate {ClearEntry();};FormClosing+=delegate {ClearEntry();};
    }
    internal void ClearEntry() {Entry.Clear();Reveal.Checked=false;Entry.UseSystemPasswordChar=true;}
    void Guard(Action action) {
        try {action();}
        catch(ArgumentException) {feedback.Text="Enter a printable API key of 1–512 characters without spaces.";}
        catch(Exception) {feedback.Text="Operation unavailable. Check this account’s vault or Edge availability.";RefreshStatus();}
    }
    void Display(Receipt r) {
        StatusLabel.Text="Current authentication status  •  "+r.Status;
        ClockLabel.Text="Last successful check  •  "+r.TimeText;
    }
    void RefreshStatus() {
        try{Display(center.Current(active));}catch(Exception){Display(new Receipt(Status.VaultUnavailable,null));}
    }
    void SelectCard() {
        active=(Provider)Selector.SelectedItem;if(active==null)return;
        ClearEntry();NameLabel.Text=active.Name;capability.Text=active.Capability;account.Text=active.AccountNote;
        for(int i=0;i<Links.Length;i++) {
            Links[i].Enabled=Catalog.ValidLink(active,active.Links[i]);
            string label=new[]{"Website","Key management","Documentation","Usage / limits","Pricing"}[i];
            Links[i].Text=Links[i].Enabled?label:label+" unavailable";
            Links[i].AccessibleName=active.Name+" "+Links[i].Text;
        }
        TestKey.Enabled=active.CanCheck;checkNote.Text=active.CanCheck?active.CheckNote+"  GET "+StatusTransport.Address:"Connection test disabled. "+active.CheckNote;
        feedback.Text="";RefreshStatus();
    }
}
internal static class Program {
    [STAThread] static int Main(string[] args) {
        try {
            Application.EnableVisualStyles();Application.SetCompatibleTextRenderingDefault(false);
            if(args.Length==1 && args[0]=="--test") return Checks.Run();
            if(args.Length==1 && args[0]=="--vault-test") return Checks.VaultRoundtrip();
            if(args.Length==2 && args[0]=="--smoke") return Checks.Smoke(args[1]);
            if(args.Length!=0) return 2;
            bool first;
            string sid=WindowsIdentity.GetCurrent().User.Value;
            using(var mutex=new Mutex(true,@"Global\DragonHydraRegenesis.ProviderCenter."+sid,out first)) {
                if(!first){MessageBox.Show("The provider center is already open in this session.");return 0;}
                var model=new Center(new WindowsVault(),new StatusTransport(),()=>DateTime.UtcNow);
                using(var form=new CenterForm(model,msg=>MessageBox.Show(msg,"Provider center",MessageBoxButtons.YesNo,MessageBoxIcon.Question,MessageBoxDefaultButton.Button2)==DialogResult.Yes,CenterForm.OpenEdge)) Application.Run(form);
            }
            return 0;
        } catch(Exception) {Console.Error.WriteLine("Provider center unavailable.");return 1;}
    }
}
}
