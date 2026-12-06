using System;
using System.Collections.Generic;
using System.Linq;

namespace Regenesis.Center {
internal sealed class Provider {
    internal readonly string Id, Name, Capability, AccountNote, CheckNote;
    internal readonly string[] Links;
    internal bool CanCheck { get { return Id == "apisports"; } }
    internal Provider(string id,string name,string capability,string home,string keys,string docs,string usage,string pricing,string accountNote,string checkNote) {
        Id=id; Name=name; Capability=capability; AccountNote=accountNote; CheckNote=checkNote;
        Links=new[]{home,keys,docs,usage,pricing};
    }
    public override string ToString() { return Name; }
}
internal static class Catalog {
    internal static readonly Provider[] All={
        new Provider("apisports", "API-Football (API-Sports)", "Fixture, league and results API v3. Direct API-Sports credentials.", "https://www.api-football.com/", "https://dashboard.api-football.com/", "https://www.api-football.com/documentation-v3", "https://dashboard.api-football.com/", "https://www.api-football.com/pricing", "Account → My Access.", "Direct API-Sports status metadata only. The official v3 guide exempts this call from daily quota."),
        new Provider("apifootball", "APIfootball.com", "Football scores, standings and historical statistics.", "https://apifootball.com/", "https://apifootball.com/login/", "https://apifootball.com/documentation/", null, "https://apifootball.com/", "Account login. The direct authenticated key screen is unverified.", "Documented football requests use a key in the query string."),
        new Provider("sportsdb", "TheSportsDB", "Community sports events, teams and artwork. V2 uses a dedicated key.", "https://www.thesportsdb.com/", "https://www.thesportsdb.com/user_login.php", "https://www.thesportsdb.com/docs_api", null, "https://www.thesportsdb.com/pricing", "Account login. The dedicated key requires an eligible account.", "Free public examples cannot verify a dedicated user credential. No quota-exempt authenticated status call verified."),
        new Provider("highlightly", "Highlightly", "Football match metadata, statistics and highlights.", "https://highlightly.net/", "https://highlightly.net/dashboard", "https://highlightly.net/football-api/documentation/", "https://highlightly.net/football-api/documentation/getting-started/pagination/", "https://highlightly.net/football-api/", "Official dashboard. The legacy SCRAPP contract described RapidAPI delivery.", "Authenticated sport data may consume request quota."),
        new Provider("footballdata", "football-data.org", "Football competitions, fixtures and standings. API v4.", "https://www.football-data.org/", "https://www.football-data.org/client/login", "https://docs.football-data.org/general/v4/index.html", "https://docs.football-data.org/general/v4/policies.html", "https://www.football-data.org/pricing", "Client login. Registration is separate.", "The v4 limits apply to authenticated data calls. No exempt account check verified."),
        new Provider("sportmonks", "Sportmonks", "Football fixtures, events and statistics. API v3.", "https://www.sportmonks.com/", "https://my.sportmonks.com/login", "https://docs.sportmonks.com/v3/welcome/authentication", "https://docs.sportmonks.com/v3/api/rate-limit", "https://www.sportmonks.com/football-api/plans-pricing/", "MySportmonks → settings → API tokens.", "The documented authenticated requests count toward rate limits."),
        new Provider("allsports", "AllSportsAPI", "Soccer fixtures, standings and results.", "https://allsportsapi.com/", "https://allsportsapi.com/login", "https://allsportsapi.com/soccer-football-api-documentation", null, "https://allsportsapi.com/soccer-football-api#plans", "Account login. Direct authenticated key screen unverified.", "Documented football requests use a query credential."),
        new Provider("theodds", "The Odds API", "Historical sports market observations. Catalog information only.", "https://the-odds-api.com/", "https://dash.the-odds-api.com/", "https://the-odds-api.com/liveapi/guides/v4/", "https://the-odds-api.com/manage/troubleshoot-unexpected-usage.html", "https://the-odds-api.com/#get-access", "Only keys newly supplied for the official hyphenated provider. Legacy theoddsapi_com identity is excluded. No migration.", "Provider requires query-string credentials for v4. Legacy keys are never migrated or tested."),
        new Provider("sportradar", "Sportradar", "Sports data feeds and soccer event coverage.", "https://sportradar.com/", "https://marketplace.sportradar.com/login", "https://developer.sportradar.com/soccer/reference/soccer-api-overview", "https://developer.sportradar.com/getting-started/docs/your-account", null, "Marketplace account. Legacy console login redirects to Marketplace. Sales pricing is contract-specific.", "Trial and production usage are metered. No exempt header-only status check verified."),
        new Provider("sportsdataio", "SportsDataIO", "Soccer scores, schedules and statistics.", "https://sportsdata.io/", "https://entry.sportsdata.io/user/login", "https://sportsdata.io/developers/api-documentation/soccer", null, "https://sportsdata.io/pricing", "Account login. Private subscription and key controls unverified.", "No documented quota-exempt authenticated metadata call verified."),
        new Provider("openai", "OpenAI", "Responses API for text and multimodal model services.", "https://openai.com/", "https://platform.openai.com/api-keys", "https://developers.openai.com/api/docs/", "https://platform.openai.com/usage", "https://developers.openai.com/api/docs/pricing", "API platform project keys.", "No explicit no-charge authentication guarantee verified for a project key. Generation is outside the center."),
        new Provider("anthropic", "Anthropic", "Claude Messages API for model generation.", "https://www.anthropic.com/", "https://platform.claude.com/keys/api-keys", "https://platform.claude.com/docs/en/api/overview", "https://platform.claude.com/spending/api-usage", "https://platform.claude.com/docs/en/about-claude/pricing", "Claude Console → settings → keys. Legacy Anthropic Console has moved.", "No explicit no-charge authentication guarantee verified for a workspace key. Messages are outside the center.")
    };
    internal static Provider Get(string id) { return All.Single(p=>p.Id==id); }
    internal static bool ValidLink(Provider p,string value) {
        Uri u; return All.Contains(p) && value!=null && p.Links.Contains(value) && Uri.TryCreate(value,UriKind.Absolute,out u) && u.Scheme=="https" && u.IsDefaultPort && u.UserInfo.Length==0 && u.Query.Length==0;
    }
}
}
