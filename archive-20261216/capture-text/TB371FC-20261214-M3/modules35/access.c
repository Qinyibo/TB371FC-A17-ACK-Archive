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
    int trial=!strcmp(argv[2],"trial");
    int count=check("vendor_init","vendor_init","capability","sys_module",0);
    count+=check("vendor_init","vendor_file","system","module_load",0);
    count+=check("vendor_init","vendor_kernel_modules","system","module_load",0);
    count+=check("init","vendor_modprobe","process","transition",1);
    count+=check("vendor_modprobe","vendor_toolbox_exec","file","entrypoint",1);
    count+=check("vendor_modprobe","vendor_modprobe","capability","sys_module",1);
    count+=check("vendor_modprobe","vendor_kernel_modules","system","module_load",1);
    count+=check("vendor_modprobe","vendor_kernel_modules","file","open",1);
    count+=check("vendor_modprobe","vendor_kernel_modules","file","read",1);
    count+=check("vendor_modprobe","vendor_tb_tfa_firmware","system","firmware_load",trial);
    count+=check("vendor_modprobe","vendor_tb_tfa_firmware","file","read",1);
    count+=check("kernel","vendor_tb_tfa_firmware","system","firmware_load",trial);
    count+=check("kernel","vendor_tb_tfa_firmware","file","read",trial);
    count+=check("vendor_init","vendor_tb_tfa_firmware","system","firmware_load",!trial);
    count+=check("vendor_modprobe","vendor_kernel_modules","file","getattr",1);
    count+=check("vendor_modprobe","vendor_firmware_file","dir","search",1);
    count+=check("vendor_modprobe","vendor_tb_tfa_firmware","file","open",1);
    count+=check("vendor_modprobe","vendor_tb_tfa_firmware","file","getattr",1);
    count+=check("kernel","vendor_tb_tfa_firmware","file","open",trial);
    count+=check("kernel","vendor_tb_tfa_firmware","file","getattr",trial);
    printf("Unexpected decisions %d\n",count);
    return count!=0;
}
