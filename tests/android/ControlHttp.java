import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;

/**
 * Shell-uid client for the catalogue control port. The instrumented tests run
 * in the app process, where cleartext is denied and the socket sample allows
 * only port 8443. app_process runs this class as the shell user instead.
 */
public final class ControlHttp {
    private ControlHttp() {}

    public static void main(String[] args) {
        if (args.length != 1) {
            System.err.println("control path required");
            System.exit(2);
        }
        String path = args[0];
        if (!path.equals("/status") && !path.startsWith("/control?")) {
            System.err.println("bad control path: " + path);
            System.exit(2);
        }
        HttpURLConnection conn = null;
        try {
            URL url = new URL("http://127.0.0.1:8444" + path);
            conn = (HttpURLConnection) url.openConnection();
            conn.setConnectTimeout(5000);
            conn.setReadTimeout(5000);
            conn.setRequestMethod("GET");
            conn.setRequestProperty("Connection", "close");
            conn.setInstanceFollowRedirects(false);
            int code = conn.getResponseCode();
            InputStream in = code >= 400 ? conn.getErrorStream() : conn.getInputStream();
            ByteArrayOutputStream out = new ByteArrayOutputStream();
            if (in != null) {
                byte[] buf = new byte[4096];
                int n;
                while ((n = in.read(buf)) >= 0) {
                    out.write(buf, 0, n);
                }
                in.close();
            }
            String body = out.toString("UTF-8");
            System.out.print(body);
            if (code != 200) {
                System.err.println("control HTTP " + code);
                System.exit(1);
            }
        } catch (Exception err) {
            System.err.println(err.getClass().getName() + ": " + err.getMessage());
            System.exit(1);
        } finally {
            if (conn != null) {
                conn.disconnect();
            }
        }
    }
}
