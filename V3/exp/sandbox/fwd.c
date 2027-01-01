/* mti-fwd: TCP 127.0.0.1:PORT -> unix socket forwarder used INSIDE the V3 subject sandbox (network namespace with
 * loopback only).  Usage: mti-fwd PORT SOCKPATH READYFILE.  Forks one child per connection; exits when its parent
 * namespace dies.  It can only reach the unix socket that the sandbox binds (the referee relay for that port). */
#include <arpa/inet.h>
#include <errno.h>
#include <fcntl.h>
#include <netinet/in.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/select.h>
#include <sys/socket.h>
#include <sys/un.h>
#include <unistd.h>

static void pump(int a, int b) {
    char buf[65536];
    fd_set fs;
    for (;;) {
        FD_ZERO(&fs); FD_SET(a, &fs); FD_SET(b, &fs);
        int m = (a > b ? a : b) + 1;
        if (select(m, &fs, NULL, NULL, NULL) < 0) { if (errno == EINTR) continue; return; }
        int src = FD_ISSET(a, &fs) ? a : b, dst = src == a ? b : a;
        ssize_t n = read(src, buf, sizeof buf);
        if (n <= 0) { shutdown(dst, SHUT_WR); return; }
        ssize_t o = 0;
        while (o < n) { ssize_t w = write(dst, buf + o, n - o); if (w <= 0) return; o += w; }
    }
}

int main(int argc, char **argv) {
    if (argc < 4) { fprintf(stderr, "usage: mti-fwd PORT SOCK READYFILE\n"); return 2; }
    signal(SIGCHLD, SIG_IGN);
    int s = socket(AF_INET, SOCK_STREAM, 0), one = 1;
    setsockopt(s, SOL_SOCKET, SO_REUSEADDR, &one, sizeof one);
    struct sockaddr_in ad; memset(&ad, 0, sizeof ad);
    ad.sin_family = AF_INET; ad.sin_port = htons(atoi(argv[1])); ad.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
    if (bind(s, (struct sockaddr *)&ad, sizeof ad) < 0 || listen(s, 16) < 0) { perror("bind"); return 1; }
    int fd = open(argv[3], O_CREAT | O_WRONLY, 0600); if (fd >= 0) close(fd);
    for (;;) {
        int c = accept(s, NULL, NULL);
        if (c < 0) continue;
        if (fork() == 0) {
            close(s);
            int u = socket(AF_UNIX, SOCK_STREAM, 0);
            struct sockaddr_un ua; memset(&ua, 0, sizeof ua); ua.sun_family = AF_UNIX;
            strncpy(ua.sun_path, argv[2], sizeof ua.sun_path - 1);
            if (connect(u, (struct sockaddr *)&ua, sizeof ua) < 0) { close(c); _exit(1); }
            pump(c, u);
            _exit(0);
        }
        close(c);
    }
}
