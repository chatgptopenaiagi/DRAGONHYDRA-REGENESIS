"""Read public documentation only. Never invoke a provider API or use user credentials."""
import concurrent.futures
import datetime
import json
import sys
import urllib.error
import urllib.parse
import urllib.request

PAGES = [
    "https://www.api-football.com/",
    "https://dashboard.api-football.com/",
    "https://www.api-football.com/documentation-v3",
    "https://www.api-football.com/pricing",
    "https://apifootball.com/",
    "https://apifootball.com/login/",
    "https://apifootball.com/documentation/",
    "https://www.thesportsdb.com/",
    "https://www.thesportsdb.com/user_login.php",
    "https://www.thesportsdb.com/docs_api",
    "https://www.thesportsdb.com/pricing",
    "https://highlightly.net/",
    "https://highlightly.net/dashboard",
    "https://highlightly.net/football-api/documentation/",
    "https://highlightly.net/football-api/documentation/getting-started/pagination/",
    "https://highlightly.net/football-api/",
    "https://www.football-data.org/",
    "https://www.football-data.org/client/login",
    "https://docs.football-data.org/general/v4/index.html",
    "https://docs.football-data.org/general/v4/policies.html",
    "https://www.football-data.org/pricing",
    "https://www.sportmonks.com/",
    "https://my.sportmonks.com/login",
    "https://docs.sportmonks.com/v3/welcome/authentication",
    "https://docs.sportmonks.com/v3/api/rate-limit",
    "https://www.sportmonks.com/football-api/plans-pricing/",
    "https://allsportsapi.com/",
    "https://allsportsapi.com/login",
    "https://allsportsapi.com/soccer-football-api-documentation",
    "https://allsportsapi.com/soccer-football-api#plans",
    "https://the-odds-api.com/",
    "https://dash.the-odds-api.com/",
    "https://the-odds-api.com/liveapi/guides/v4/",
    "https://the-odds-api.com/manage/troubleshoot-unexpected-usage.html",
    "https://the-odds-api.com/#get-access",
    "https://sportradar.com/",
    "https://marketplace.sportradar.com/login",
    "https://developer.sportradar.com/soccer/reference/soccer-api-overview",
    "https://developer.sportradar.com/getting-started/docs/your-account",
    "https://sportsdata.io/",
    "https://entry.sportsdata.io/user/login",
    "https://sportsdata.io/developers/api-documentation/soccer",
    "https://sportsdata.io/pricing",
    "https://openai.com/",
    "https://platform.openai.com/api-keys",
    "https://developers.openai.com/api/docs/",
    "https://platform.openai.com/usage",
    "https://developers.openai.com/api/docs/pricing",
    "https://www.anthropic.com/",
    "https://platform.claude.com/keys/api-keys",
    "https://platform.claude.com/docs/en/api/overview",
    "https://platform.claude.com/spending/api-usage",
    "https://platform.claude.com/docs/en/about-claude/pricing"
]
HOSTS = {urllib.parse.urlsplit(url).hostname for url in PAGES} | {
    "auth.openai.com", "accounts.anthropic.com", "claude.ai", "console.anthropic.com",
    "console.sportradar.com", "login.sportradar.com", "developers.openai.com",
    "my.sportmonks.com", "openai.com", "www.apifootball.com", "platform.claude.com",
}
class BoundRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        dest = urllib.parse.urlsplit(newurl)
        self.trace.append([code, dest.hostname, dest.path])
        if dest.scheme != "https" or dest.hostname not in HOSTS or dest.username or dest.password or dest.port not in (443, None):
            return None
        return super().redirect_request(req, fp, code, msg, headers, newurl)

def check(url):
    redirect = BoundRedirect()
    redirect.trace = []
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), redirect)
    req = urllib.request.Request(url, headers={"User-Agent":"Mozilla/5.0 (public documentation verification)"})
    try:
        with opener.open(req, timeout=6) as response:
            status = response.status
            text = response.read(50000).decode("utf-8","replace").lower()
            login = any(word in text for word in ('type="password"', 'sign in to your account', 'log in to your account'))
    except urllib.error.HTTPError as error:
        status, login = error.code, False
        error.close()
    except (OSError, ValueError):
        status, login = "unreachable", False
    return {"url":url,"status":status,"redirects":redirect.trace,"login_marker":login}

if __name__ == "__main__":
    if sys.argv[1:] != ["--public-pages"]:
        raise SystemExit("Pass --public-pages for unauthenticated documentation checks.")
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        print(json.dumps({"observed_utc": datetime.datetime.now(datetime.UTC).isoformat(),
                          "results": list(pool.map(check, PAGES))}, indent=2))
