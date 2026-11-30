// WA Lookup API example: single, batch, bulk.
//
//	export WALOOKUP_API_KEY=sk_your_api_key
//	MODE=single go run .
//
// Environment: MODE, SERVICE_TYPE, IDENTIFIER, IDENTIFIERS, FILE, COUNTRY, TASK_ID, API_BASE_URL.
package main

import (
	"bytes"
	"encoding/json"
	"fmt"
	"io"
	"mime/multipart"
	"net/http"
	"os"
	"path/filepath"
	"strings"
	"time"
)

var defaultService = map[string]string{"single": "ws_profile", "batch": "ws_profile", "bulk": "ws_profile_batch"}

func env(name, fallback string) string {
	if v, ok := os.LookupEnv(name); ok {
		return v
	}
	return fallback
}

var (
	base = strings.TrimRight(env("API_BASE_URL", "https://api.walookup.com"), "/")
	key  = os.Getenv("WALOOKUP_API_KEY")
)

func call(method, path, contentType string, body io.Reader, timeout time.Duration) map[string]any {
	req, err := http.NewRequest(method, base+path, body)
	check(err)
	req.Header.Set("X-API-Key", key)
	if contentType != "" {
		req.Header.Set("Content-Type", contentType)
	}
	resp, err := (&http.Client{Timeout: timeout}).Do(req)
	check(err)
	defer resp.Body.Close()
	var payload map[string]any
	check(json.NewDecoder(resp.Body).Decode(&payload))
	if resp.StatusCode >= 300 {
		fail(fmt.Sprintf("HTTP %d: code=%v msg=%v", resp.StatusCode, payload["code"], payload["msg"]))
	}
	return payload
}

func callJSON(path string, body any, timeout time.Duration) map[string]any {
	raw, err := json.Marshal(body)
	check(err)
	return call("POST", path, "application/json", bytes.NewReader(raw), timeout)
}

// callFile uploads fields in order (country before file), then the file.
func callFile(path string, fields [][2]string, file string, timeout time.Duration) map[string]any {
	content, err := os.ReadFile(file)
	check(err)
	var buf bytes.Buffer
	w := multipart.NewWriter(&buf)
	for _, f := range fields {
		check(w.WriteField(f[0], f[1]))
	}
	part, err := w.CreateFormFile("file", filepath.Base(file))
	check(err)
	_, err = part.Write(content)
	check(err)
	check(w.Close())
	return call("POST", path, w.FormDataContentType(), &buf, timeout)
}

func main() {
	if key == "" {
		fail("Set WALOOKUP_API_KEY first.")
	}
	mode := env("MODE", "single")
	service, ok := defaultService[mode]
	if !ok {
		fail("unsupported MODE: " + mode)
	}
	service = env("SERVICE_TYPE", service)
	var result map[string]any
	switch mode {
	case "single":
		result = callJSON("/api/v1/check", map[string]any{"service_type": service, "identifier": env("IDENTIFIER", "+12025550101")}, 60*time.Second)
	case "batch":
		ids := strings.Split(env("IDENTIFIERS", "+12025550101,+12025550102,+12025550103"), ",")
		result = callJSON("/api/v1/batch-check", map[string]any{"service_type": service, "identifiers": ids}, 330*time.Second)
	case "image":
		result = callFile("/api/v1/image/profile", [][2]string{{"service_type", service}}, env("FILE", "portrait.jpg"), 60*time.Second)
	default:
		taskID := os.Getenv("TASK_ID")
		if taskID == "" {
			fields := [][2]string{{"service_type", service}}
			if country := env("COUNTRY", "US"); country != "" {
				fields = append(fields, [2]string{"country", country})
			}
			task := callFile("/api/v1/bulk-tasks", fields, env("FILE", "../numbers.txt"), 330*time.Second)
			taskID = task["data"].(map[string]any)["id"].(string)
			fmt.Fprintln(os.Stderr, "task id:", taskID)
		}
		for {
			result = call("GET", "/api/v1/bulk-tasks/"+taskID, "", nil, 60*time.Second)
			status := result["data"].(map[string]any)["status"].(string)
			fmt.Fprintln(os.Stderr, "status:", status)
			if status != "processing" {
				break
			}
			time.Sleep(30 * time.Second) // poll no more often than every 30 seconds
		}
	}
	out, _ := json.MarshalIndent(result, "", "  ")
	fmt.Println(string(out))
}

func check(err error) {
	if err != nil {
		fail(err.Error())
	}
}

func fail(msg string) {
	fmt.Fprintln(os.Stderr, msg)
	os.Exit(1)
}
