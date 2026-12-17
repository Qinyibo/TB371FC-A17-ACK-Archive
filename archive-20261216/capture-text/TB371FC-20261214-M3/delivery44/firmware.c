// Host-only check of the merged policy file, no live policy access.
#include <sepol/sepol.h>
#include <sepol/policydb/services.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <err.h>

static sepol_security_id_t sid(const char *name, int process) {
    char ctx[192];
    snprintf(ctx, sizeof(ctx), "u:%s:%s:s0", process ? "r" : "object_r", name);
    sepol_security_id_t out;
    if (sepol_context_to_sid(ctx, strlen(ctx)+1, &out)) errx(2,"Unknown context: %s",ctx);
    return out;
}
static int check(const char *from, const char *to, const char *cl, const char *p, int expect) {
    sepol_security_class_t cls;
    sepol_access_vector_t perm;
    struct sepol_av_decision v = {0};
    int target_domain = !strcmp(cl,"process") || !strcmp(cl,"capability");
    if (sepol_string_to_security_class(cl,&cls) ||
        sepol_string_to_av_perm(cls,p,&perm) ||
        sepol_compute_av(sid(from,1),sid(to,target_domain),cls,perm,&v))
        errx(2,"Access check failed: %s.%s",cl,p);
    int allowed = (v.allowed & perm)==perm;
    printf("%s -> %s:%s %s %s\n",from,to,cl,p,allowed?"allow":"deny");
    return allowed!=expect;
}
int main(int argc, char **argv) {
    if (argc!=3) return 2;
    FILE *fp=fopen(argv[1],"rb");
    if(!fp || sepol_set_policydb_from_file(fp)!=0) errx(2,"Policy load failed");
    fclose(fp);
    int result = check("kernel","vendor_firmware_file","dir","search",1);
    result += check("kernel","vendor_firmware_file","system","firmware_load",0);
    if (!strcmp(argv[2],"with-wlan")) {
        const char *fw="vendor_tb_ath11k_firmware";
        result += check("kernel",fw,"file","read",1);
        result += check("kernel",fw,"file","open",1);
        result += check("kernel",fw,"file","getattr",1);
        result += check("kernel",fw,"system","firmware_load",1);
        result += check("kernel",fw,"file","write",0);
        result += check("vendor_init",fw,"system","firmware_load",0);
    } else if (strcmp(argv[2],"base")) {
        return 2;
    }
    return result!=0;
}
