// WA Lookup API example: single, batch, bulk.
// .NET 8:  export WALOOKUP_API_KEY=sk_your_api_key && MODE=single dotnet run
// Environment: MODE, SERVICE_TYPE, IDENTIFIER, IDENTIFIERS, FILE, COUNTRY, TASK_ID, API_BASE_URL.
using System.Net.Http.Headers;
using System.Text;
using System.Text.Json;

static string Env(string name, string fallback) => Environment.GetEnvironmentVariable(name) ?? fallback;

var baseUrl = Env("API_BASE_URL", "https://api.walookup.com").TrimEnd('/');
var key = Env("WALOOKUP_API_KEY", "");
if (key == "") { Console.Error.WriteLine("Set WALOOKUP_API_KEY first."); return 1; }
var defaultService = new Dictionary<string, string> { ["single"] = "ws_profile", ["batch"] = "ws_profile", ["bulk"] = "ws_profile_batch" };
var mode = Env("MODE", "single");
if (!defaultService.ContainsKey(mode)) { Console.Error.WriteLine("MODE must be one of: " + string.Join(", ", defaultService.Keys)); return 1; }
var service = Env("SERVICE_TYPE", defaultService[mode]);

using var http = new HttpClient { Timeout = TimeSpan.FromSeconds(330) };
http.DefaultRequestHeaders.Add("X-API-Key", key);

async Task<JsonElement> Send(HttpRequestMessage req)
{
    using var resp = await http.SendAsync(req);
    var text = await resp.Content.ReadAsStringAsync();
    if (!resp.IsSuccessStatusCode) throw new Exception($"HTTP {(int)resp.StatusCode}: {text}");
    return JsonDocument.Parse(text).RootElement.Clone();
}

Task<JsonElement> PostJson(string path, object body) =>
    Send(new HttpRequestMessage(HttpMethod.Post, baseUrl + path) { Content = new StringContent(JsonSerializer.Serialize(body), Encoding.UTF8, "application/json") });

// Fields are added in order (country before file), then the file part.
Task<JsonElement> PostFile(string path, List<(string, string)> fields, string file)
{
    var form = new MultipartFormDataContent();
    foreach (var (name, value) in fields) form.Add(new StringContent(value), name);
    var content = new ByteArrayContent(File.ReadAllBytes(file));
    content.Headers.ContentType = new MediaTypeHeaderValue("application/octet-stream");
    form.Add(content, "file", Path.GetFileName(file));
    return Send(new HttpRequestMessage(HttpMethod.Post, baseUrl + path) { Content = form });
}

JsonElement result;
switch (mode)
{
    case "single":
        result = await PostJson("/api/v1/check", new { service_type = service, identifier = Env("IDENTIFIER", "+12025550101") });
        break;
    case "batch":
        result = await PostJson("/api/v1/batch-check", new { service_type = service, identifiers = Env("IDENTIFIERS", "+12025550101,+12025550102,+12025550103").Split(',') });
        break;
    case "image":
        result = await PostFile("/api/v1/image/profile", new() { ("service_type", service) }, Env("FILE", "portrait.jpg"));
        break;
    default:
        var taskId = Env("TASK_ID", "");
        if (taskId == "")
        {
            var fields = new List<(string, string)> { ("service_type", service) };
            var country = Env("COUNTRY", "US");
            if (country != "") fields.Add(("country", country));
            var task = await PostFile("/api/v1/bulk-tasks", fields, Env("FILE", "../numbers.txt"));
            taskId = task.GetProperty("data").GetProperty("id").GetString()!;
            Console.Error.WriteLine($"task id: {taskId}");
        }
        while (true)
        {
            result = await Send(new HttpRequestMessage(HttpMethod.Get, $"{baseUrl}/api/v1/bulk-tasks/{taskId}"));
            var status = result.GetProperty("data").GetProperty("status").GetString();
            Console.Error.WriteLine($"status: {status}");
            if (status != "processing") break;
            await Task.Delay(TimeSpan.FromSeconds(30)); // poll no more often than every 30 seconds
        }
        break;
}
Console.WriteLine(JsonSerializer.Serialize(result, new JsonSerializerOptions { WriteIndented = true }));
return 0;
