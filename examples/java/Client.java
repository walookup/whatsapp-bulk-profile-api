// WA Lookup API example: single, batch, bulk.
// Java 11+, standard library only.
//   export WALOOKUP_API_KEY=sk_your_api_key
//   MODE=single java Client.java
// Environment: MODE, SERVICE_TYPE, IDENTIFIER, IDENTIFIERS, FILE, COUNTRY, TASK_ID, API_BASE_URL.
import java.io.ByteArrayOutputStream;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.Duration;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

public class Client {
    static final String BASE = env("API_BASE_URL", "https://api.walookup.com").replaceAll("/$", "");
    static final String KEY = env("WALOOKUP_API_KEY", "");
    static final Map<String, String> DEFAULT_SERVICE = Map.of("single", "ws_profile", "batch", "ws_profile", "bulk", "ws_profile_batch");
    static final HttpClient HTTP = HttpClient.newHttpClient();

    static String env(String name, String fallback) {
        String v = System.getenv(name);
        return v == null ? fallback : v;
    }

    static String quote(String s) {
        return "\"" + s.replace("\\", "\\\\").replace("\"", "\\\"") + "\"";
    }

    static String send(HttpRequest.Builder builder, int timeoutSeconds) throws Exception {
        HttpRequest req = builder.header("X-API-Key", KEY).timeout(Duration.ofSeconds(timeoutSeconds)).build();
        HttpResponse<String> resp = HTTP.send(req, HttpResponse.BodyHandlers.ofString());
        if (resp.statusCode() >= 300) throw new RuntimeException("HTTP " + resp.statusCode() + ": " + resp.body());
        return resp.body();
    }

    static String postJson(String path, String json, int timeoutSeconds) throws Exception {
        return send(HttpRequest.newBuilder(URI.create(BASE + path)).header("Content-Type", "application/json")
                .POST(HttpRequest.BodyPublishers.ofString(json)), timeoutSeconds);
    }

    // Fields are written in order (country before file), then the file part.
    static String postFile(String path, List<String[]> fields, Path file, int timeoutSeconds) throws Exception {
        String boundary = UUID.randomUUID().toString().replace("-", "");
        ByteArrayOutputStream body = new ByteArrayOutputStream();
        for (String[] f : fields) {
            body.write(("--" + boundary + "\r\nContent-Disposition: form-data; name=\"" + f[0] + "\"\r\n\r\n" + f[1] + "\r\n").getBytes(StandardCharsets.UTF_8));
        }
        body.write(("--" + boundary + "\r\nContent-Disposition: form-data; name=\"file\"; filename=\"" + file.getFileName()
                + "\"\r\nContent-Type: application/octet-stream\r\n\r\n").getBytes(StandardCharsets.UTF_8));
        body.write(Files.readAllBytes(file));
        body.write(("\r\n--" + boundary + "--\r\n").getBytes(StandardCharsets.UTF_8));
        return send(HttpRequest.newBuilder(URI.create(BASE + path)).header("Content-Type", "multipart/form-data; boundary=" + boundary)
                .POST(HttpRequest.BodyPublishers.ofByteArray(body.toByteArray())), timeoutSeconds);
    }

    static String field(String json, String name) {
        Matcher m = Pattern.compile("\"" + name + "\"\\s*:\\s*\"([^\"]*)\"").matcher(json);
        return m.find() ? m.group(1) : "";
    }

    public static void main(String[] args) throws Exception {
        if (KEY.isEmpty()) throw new IllegalStateException("Set WALOOKUP_API_KEY first.");
        String mode = env("MODE", "single");
        if (!DEFAULT_SERVICE.containsKey(mode)) throw new IllegalArgumentException("MODE must be one of " + DEFAULT_SERVICE.keySet());
        String service = env("SERVICE_TYPE", DEFAULT_SERVICE.get(mode));
        String result;
        if (mode.equals("single")) {
            result = postJson("/api/v1/check", "{\"service_type\":" + quote(service) + ",\"identifier\":" + quote(env("IDENTIFIER", "+12025550101")) + "}", 60);
        } else if (mode.equals("batch")) {
            List<String> ids = new ArrayList<>();
            for (String id : env("IDENTIFIERS", "+12025550101,+12025550102,+12025550103").split(",")) ids.add(quote(id));
            result = postJson("/api/v1/batch-check", "{\"service_type\":" + quote(service) + ",\"identifiers\":[" + String.join(",", ids) + "]}", 330);
        } else if (mode.equals("image")) {
            List<String[]> fields = new ArrayList<>();
            fields.add(new String[] {"service_type", service});
            result = postFile("/api/v1/image/profile", fields, Path.of(env("FILE", "portrait.jpg")), 60);
        } else {
            String taskId = env("TASK_ID", "");
            if (taskId.isEmpty()) {
                List<String[]> fields = new ArrayList<>();
                fields.add(new String[] {"service_type", service});
                String country = env("COUNTRY", "US");
                if (!country.isEmpty()) fields.add(new String[] {"country", country});
                taskId = field(postFile("/api/v1/bulk-tasks", fields, Path.of(env("FILE", "../numbers.txt")), 330), "id");
                System.err.println("task id: " + taskId);
            }
            while (true) {
                result = send(HttpRequest.newBuilder(URI.create(BASE + "/api/v1/bulk-tasks/" + taskId)).GET(), 60);
                String status = field(result, "status");
                System.err.println("status: " + status);
                if (!status.equals("processing")) break;
                Thread.sleep(30_000); // poll no more often than every 30 seconds
            }
        }
        System.out.println(result);
    }
}
