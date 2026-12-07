using System.Diagnostics;
using System.IO;
using System.Windows;
using System.Windows.Automation;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Media;
using Regenesis.Center;

namespace DragonHydra.Odds;
internal static class AuthorityDialog {
    internal static Window Create(Window? owner,string title,string text) {
        var dialog=new Window {Owner=owner,Title=title,SizeToContent=SizeToContent.Height,Width=510,ResizeMode=ResizeMode.NoResize,WindowStartupLocation=WindowStartupLocation.CenterOwner,ShowInTaskbar=false};
        var panel=new StackPanel{Margin=new Thickness(24)};
        panel.Children.Add(new TextBlock{Text=text,TextWrapping=TextWrapping.Wrap,FontSize=15});
        var actions=new StackPanel{Orientation=Orientation.Horizontal,HorizontalAlignment=HorizontalAlignment.Right,Margin=new Thickness(0,22,0,0)};
        var cancel=new Button{Content="Cancel",IsCancel=true,IsDefault=true,MinWidth=86,Padding=new Thickness(8,4,8,4)};
        var proceed=new Button{Content="Proceed",MinWidth=86,Padding=cancel.Padding,Margin=new Thickness(8,0,0,0)};
        cancel.Click+=(_,_)=>dialog.DialogResult=false;proceed.Click+=(_,_)=>dialog.DialogResult=true;
        actions.Children.Add(cancel);actions.Children.Add(proceed);panel.Children.Add(actions);dialog.Content=panel;
        dialog.Loaded+=(_,_)=>cancel.Focus();
        return dialog;
    }
    internal static bool Ask(Window owner,string title,string text)=>Create(owner,title,text).ShowDialog()==true;
}

internal sealed class ProviderSettings : Window {
    readonly ProviderRouting routing;
    readonly Func<string,string,bool> confirm;
    internal readonly ListBox Cards=new(){MinWidth=206,HorizontalContentAlignment=HorizontalAlignment.Stretch};
    readonly StackPanel detail=new(),links=new(){Orientation=Orientation.Horizontal},modelBox=new();
    readonly TextBlock identity=Text(26),capability=Text(14),note=Text(13),checkNote=Text(13),last=Text(13),route=Text(13);
    internal readonly TextBlock Feedback=Text(14);
    internal readonly PasswordBox Entry=new(){MaxLength=512,MinWidth=160,Padding=new Thickness(6)};
    readonly TextBox visible=new(){MaxLength=512,Visibility=Visibility.Collapsed,Padding=new Thickness(6)};
    readonly CheckBox reveal=new(){Content="Show typed key",Margin=new Thickness(0,4,0,4)};
    internal readonly Button SaveKey=Button("Save / replace"),RemoveKey=Button("Remove"),Test=Button("Test connection"),Discover=Button("Discover models"),Use=Button("Use for this session"),Local=Button("Use local mode");
    internal readonly ComboBox Models=new(){MinWidth=190,Margin=new Thickness(0,5,0,4),Padding=new Thickness(4)};
    internal Task Pending{get;private set;}=Task.CompletedTask;
    Provider Current=Catalog.All[0];bool running;
    static readonly Brush Slate=new SolidColorBrush(Color.FromRgb(32,55,67));
    static TextBlock Text(double size)=>new(){FontSize=size,TextWrapping=TextWrapping.Wrap,Margin=new Thickness(0,3,0,4),Foreground=Slate};
    static Button Button(string label)=>new(){Content=label,Padding=new Thickness(10,4,10,4),Margin=new Thickness(0,2,6,3)};
    static StackPanel Row(params UIElement[] children){var s=new StackPanel{Orientation=Orientation.Horizontal};foreach(var item in children)s.Children.Add(item);return s;}
    static void Label(StackPanel into,string title){var t=Text(15);t.Text=title;t.FontWeight=FontWeights.SemiBold;t.Margin=new Thickness(0,14,0,3);into.Children.Add(t);}
    internal ProviderSettings(Window owner,ProviderRouting routing,Func<string,string,bool>? ask=null){
        this.routing=routing;confirm=ask??((title,text)=>AuthorityDialog.Ask(this,title,text));
        Owner=owner;Title="API Integration Center";Width=930;Height=Math.Min(812,SystemParameters.WorkArea.Height*.94);MinWidth=720;MinHeight=450;
        WindowStartupLocation=WindowStartupLocation.CenterOwner;ShowInTaskbar=false;Background=Brushes.White;
        var outer=new DockPanel();Content=outer;
        var heading=new StackPanel{Background=Slate,Margin=new Thickness(0),};
        heading.Children.Add(new TextBlock{Text="API Integration Center",Foreground=Brushes.White,FontSize=24,FontWeight=FontWeights.SemiBold,Margin=new Thickness(18,12,16,2)});
        route.Foreground=Brushes.White;route.Margin=new Thickness(18,0,14,12);heading.Children.Add(route);DockPanel.SetDock(heading,Dock.Top);outer.Children.Add(heading);
        var side=new DockPanel{Width=232,Margin=new Thickness(12)};
        var label=Text(14);label.Text="Providers";label.FontWeight=FontWeights.SemiBold;DockPanel.SetDock(label,Dock.Top);side.Children.Add(label);
        AutomationProperties.SetName(Cards,"Provider cards");
        foreach(var p in Catalog.All){
            var card=new ListBoxItem{Content=p.Name,Tag=p,Padding=new Thickness(9,8,5,8)};
            AutomationProperties.SetName(card,p.Name);Cards.Items.Add(card);
        }
        side.Children.Add(Cards);DockPanel.SetDock(side,Dock.Left);outer.Children.Add(side);
        detail.Margin=new Thickness(10,14,20,16);outer.Children.Add(new ScrollViewer{Content=detail,VerticalScrollBarVisibility=ScrollBarVisibility.Auto});
        identity.FontWeight=FontWeights.SemiBold;detail.Children.Add(identity);detail.Children.Add(capability);detail.Children.Add(links);detail.Children.Add(note);
        Label(detail,"Credential");AutomationProperties.SetName(Entry,"New API key, masked");AutomationProperties.SetName(visible,"New API key, visible");detail.Children.Add(Entry);detail.Children.Add(visible);detail.Children.Add(reveal);detail.Children.Add(Row(SaveKey,RemoveKey));
        Label(detail,"Authentication");detail.Children.Add(last);detail.Children.Add(checkNote);detail.Children.Add(Row(Test));
        Label(modelBox,"Model selection");modelBox.Children.Add(Row(Discover));AutomationProperties.SetName(Models,"Available provider models");modelBox.Children.Add(Models);modelBox.Children.Add(Row(Use,Local));detail.Children.Add(modelBox);
        Label(detail,"Activity");detail.Children.Add(Feedback);AutomationProperties.SetLiveSetting(Feedback,AutomationLiveSetting.Polite);
        Cards.SelectionChanged+=(_,_)=>{if(Cards.SelectedItem is ListBoxItem {Tag:Provider p}){Clear();Current=p;Feedback.Text="Ready.";Refresh();}};
        reveal.Checked+=(_,_)=>{visible.Text=Entry.Password;Entry.Clear();Entry.Visibility=Visibility.Collapsed;visible.Visibility=Visibility.Visible;};
        reveal.Unchecked+=(_,_)=>{Entry.Password=visible.Text;visible.Clear();visible.Visibility=Visibility.Collapsed;Entry.Visibility=Visibility.Visible;};
        Deactivated+=(_,_)=>Clear();Closed+=(_,_)=>Clear();Closing+=(_,e)=>{if(running)e.Cancel=true;};
        SaveKey.Click+=(_,_)=>Run(async()=>{
            string candidate=reveal.IsChecked==true?visible.Text:Entry.Password;Clear();
            if(candidate.Length==0){Feedback.Text="Enter a new key first.";return;}
            if(confirm("Save credential","Save or replace the "+Current.Name+" API key in Windows Credential Manager?")){routing.Save(Current,candidate);Feedback.Text="Key saved. Verification cleared.";}
            await Task.CompletedTask;
        });
        RemoveKey.Click+=(_,_)=>Run(()=>{if(confirm("Remove credential","Remove the "+Current.Name+" key from Windows Credential Manager?")){routing.Remove(Current);Feedback.Text="Key removed.";}return Task.CompletedTask;});
        Test.Click+=(_,_)=>Run(async()=>{var p=Current;var result=await Task.Run(()=>routing.Accounts.OnUserCheck(p,true));Feedback.Text=p.Name+" · "+result.Status;});
        Discover.Click+=(_,_)=>Run(async()=>{var r=await routing.Request(new(Current,CloudOperation.ListModels,null,false,false),c=>confirm("Authorize provider request",c.Disclosure),CancellationToken.None);Feedback.Text=r.Status+(r.Models==null?"":" · "+r.Models.Length+" available on this page");});
        Use.Click+=(_,_)=>Run(()=>{if(Models.SelectedItem is string m){routing.Select(Current,m);Feedback.Text="Model selected. Each cloud request requires confirmation.";}return Task.CompletedTask;});
        Local.Click+=(_,_)=>Run(()=>{routing.Local();Feedback.Text="Cloud interpretation disabled.";return Task.CompletedTask;});
        Models.SelectionChanged+=(_,_)=>Use.IsEnabled=Models.SelectedItem is string;
        Cards.SelectedIndex=0;
    }
    void Clear(){Entry.Clear();visible.Clear();reveal.IsChecked=false;}
    void Run(Func<Task> action){if(!running)Pending=Execute(action);}
    async Task Execute(Func<Task> action){
        running=true;Cards.IsEnabled=detail.IsEnabled=false;
        try{await action();}
        catch(ArgumentException){Feedback.Text="Key rejected. Enter 1–512 printable non-space ASCII characters.";}
        catch(Exception){Feedback.Text="Operation unavailable. Local instruments remain available.";}
        finally{running=false;Cards.IsEnabled=detail.IsEnabled=true;Refresh();}
    }
    void Refresh(){
        var p=Current;identity.Text=p.Name;capability.Text=p.Capability;note.Text=p.AccountNote;checkNote.Text=p.CheckNote;
        route.Text=routing.Active is {} active?"Cloud by confirmation · "+active.Name+" / "+routing.Selections[active.Id]:"Local mode · Cloud interpretation disabled";
        Test.IsEnabled=p.CanCheck;links.Children.Clear();
        string[] labels=["Home","Account","Docs","Usage","Pricing"];
        for(int i=0;i<labels.Length;i++){var url=p.Links[i];var b=Button(labels[i]);b.IsEnabled=Catalog.ValidLink(p,url);b.ToolTip=b.IsEnabled?url:"Unavailable";AutomationProperties.SetName(b,p.Name+" "+labels[i]);b.Click+=(_,_)=>{try{OpenLink(p,url);}catch{Feedback.Text="Microsoft Edge is unavailable.";}};links.Children.Add(b);}
        try{var r=routing.Accounts.Current(p);var status=r.Status==Status.Untested?routing.KeyChanges.GetValueOrDefault(p.Id,"Untested"):r.Status.ToString();last.Text=status+"   ·   Last successful account check: "+r.TimeText;
            if(routing.LastOperation.TryGetValue(p.Id,out var operation))last.Text+="\n"+operation;}
        catch{last.Text="Credential Manager unavailable · local mode available";}
        modelBox.Visibility=p.Id is "openai" or "anthropic"?Visibility.Visible:Visibility.Collapsed;
        string? selected=Models.SelectedItem as string;
        Models.ItemsSource=routing.Listings.GetValueOrDefault(p.Id,[]);
        Models.SelectedItem=routing.Selections.GetValueOrDefault(p.Id)??selected;
        if(Models.SelectedIndex<0 && Models.Items.Count>0)Models.SelectedIndex=0;
        Use.IsEnabled=Models.SelectedItem is string;
    }
    static void OpenLink(Provider p,string url){
        if(!Catalog.ValidLink(p,url))return;
        foreach(var folder in new[]{Environment.SpecialFolder.ProgramFilesX86,Environment.SpecialFolder.ProgramFiles}){
            var exe=Path.Combine(Environment.GetFolderPath(folder),@"Microsoft\Edge\Application\msedge.exe");
            if(File.Exists(exe)){var info=new ProcessStartInfo(exe){UseShellExecute=false};info.ArgumentList.Add(url);Process.Start(info)?.Dispose();return;}
        }
        throw new FileNotFoundException();
    }
}
