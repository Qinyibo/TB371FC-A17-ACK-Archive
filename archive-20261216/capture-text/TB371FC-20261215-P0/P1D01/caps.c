#include <stdio.h>
#include <inttypes.h>
#include <fcntl.h>
#include <unistd.h>
#include <sys/ioctl.h>
#include <drm/drm.h>
#include <drm/drm_mode.h>
static int fd;
static int props(uint32_t type,uint32_t id) {
    uint32_t ids[256];uint64_t values[256];
    struct drm_mode_obj_get_properties p={.obj_id=id,.obj_type=type,.count_props=256,
        .props_ptr=(uintptr_t)ids,.prop_values_ptr=(uintptr_t)values};
    if(ioctl(fd,DRM_IOCTL_MODE_OBJ_GETPROPERTIES,&p)<0){perror("properties");return 1;}
    if(p.count_props>256)return 2;
    printf("id=%u props=%u\n",id,p.count_props);
    for(unsigned j=0;j<p.count_props;j++) {
        struct drm_mode_get_property m={.prop_id=ids[j]};
        if(ioctl(fd,DRM_IOCTL_MODE_GETPROPERTY,&m)<0){perror("property");return 3;}
        printf("  %s=%" PRIu64 "\n",m.name,(uint64_t)values[j]);
    }
    return 0;
}
int main(void){
    fd=open("/dev/dri/card0",O_RDONLY|O_CLOEXEC);
    if(fd<0){perror("card");return 1;}
    struct drm_set_client_cap cap={.capability=DRM_CLIENT_CAP_ATOMIC,.value=1};
    if(ioctl(fd,DRM_IOCTL_SET_CLIENT_CAP,&cap)<0){perror("client");return 2;}
    uint32_t connectors[32],crtcs[32];
    struct drm_mode_card_res r={.connector_id_ptr=(uintptr_t)connectors,.count_connectors=32,
        .crtc_id_ptr=(uintptr_t)crtcs,.count_crtcs=32};
    if(ioctl(fd,DRM_IOCTL_MODE_GETRESOURCES,&r)<0){perror("resources");return 3;}
    if(!r.count_connectors||r.count_connectors>32||r.count_crtcs>32)return 4;
    for(unsigned i=0;i<r.count_connectors;i++){
        struct drm_mode_get_connector c={.connector_id=connectors[i],.count_modes=1};
        struct drm_mode_modeinfo m;
        c.modes_ptr=(uintptr_t)&m;
        if(ioctl(fd,DRM_IOCTL_MODE_GETCONNECTOR,&c)<0){perror("connector");return 5;}
        printf("connector type=%u connection=%u modes=%u ",c.connector_type,c.connection,c.count_modes);
        if(props(DRM_MODE_OBJECT_CONNECTOR,c.connector_id))return 6;
    }
    for(unsigned i=0;i<r.count_crtcs;i++){
        printf("CRTC ");
        if(props(DRM_MODE_OBJECT_CRTC,crtcs[i]))return 7;
    }
    close(fd);
    return 0;
}
