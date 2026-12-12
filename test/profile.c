#define _GNU_SOURCE
#include <grp.h>
#include <sched.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/mount.h>
#include <sys/prctl.h>
#include <unistd.h>

#define DIR "/data/local/pocketfit-htp"

int main(int argc, char **argv)
{
    if (argc < 2) {
        fprintf(stderr, "usage: profile /absolute/path/to/program [args...]\n");
        return 2;
    }
    if (unshare(CLONE_NEWNS) || mount(NULL, "/", NULL, MS_REC | MS_PRIVATE, NULL) ||
        mount(DIR "/soc-id", "/sys/devices/soc0/soc_id", NULL, MS_BIND, NULL)) {
        perror("create private HTP profile");
        return 1;
    }
    if (setgroups(0, NULL) || setgid(2000) || setuid(2000) ||
        prctl(PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0)) {
        perror("drop privileges");
        return 1;
    }
    if (setenv("LD_LIBRARY_PATH", DIR ":/vendor/lib64", 1) ||
        setenv("ADSP_LIBRARY_PATH", DIR ";/vendor/dsp/cdsp;/vendor/lib/rfsa/adsp", 1)) {
        perror("configure QNN");
        return 1;
    }
    execv(argv[1], argv + 1);
    perror("execute");
    return 1;
}
