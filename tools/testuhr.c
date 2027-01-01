/* Nur für Tests: verschiebt die Kalenderuhr (CLOCK_REALTIME, time, gettimeofday) um MT_UHR_VERSATZ Sekunden; die monotone Uhr (Wartezeiten) bleibt unberührt. Siehe tools/testuhr.sh. */
#define _GNU_SOURCE
#include <dlfcn.h>
#include <stdlib.h>
#include <sys/time.h>
#include <time.h>

static long versatz(void) { const char *v = getenv("MT_UHR_VERSATZ"); return v ? atol(v) : 0; }

int clock_gettime(clockid_t uhr, struct timespec *t) {
    static int (*echt)(clockid_t, struct timespec *);
    if (!echt) echt = dlsym(RTLD_NEXT, "clock_gettime");
    int r = echt(uhr, t);
    if (!r && (uhr == CLOCK_REALTIME || uhr == CLOCK_REALTIME_COARSE)) t->tv_sec += versatz();
    return r;
}
int gettimeofday(struct timeval *restrict t, void *restrict z) {
    static int (*echt)(struct timeval *, void *);
    if (!echt) echt = (int (*)(struct timeval *, void *))dlsym(RTLD_NEXT, "gettimeofday");
    int r = echt(t, z);
    if (!r && t) t->tv_sec += versatz();
    return r;
}
time_t time(time_t *p) {
    struct timespec t;
    clock_gettime(CLOCK_REALTIME, &t);
    if (p) *p = t.tv_sec;
    return t.tv_sec;
}
