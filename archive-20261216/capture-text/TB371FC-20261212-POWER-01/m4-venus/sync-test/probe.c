#include <dlfcn.h>
#include <stdio.h>
int main(void) {
    void *module = dlopen("libui.so", RTLD_NOW | RTLD_LOCAL);
    if (module == NULL) {
        fprintf(stderr, "%s\n", dlerror());
        return 1;
    }
    puts("A17 libui.so: RTLD_NOW OK");
    return dlclose(module) != 0;
}
