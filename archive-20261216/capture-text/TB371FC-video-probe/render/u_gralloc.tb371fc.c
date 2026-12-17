/*
 * Mesa 3-D graphics library
 *
 * Copyright (C) 2022 Roman Stratiienko (<EMAIL>)
 * SPDX-License-Identifier: MIT
 */

#include "u_gralloc_internal.h"

#include <assert.h>
#include <errno.h>

#include "drm-uapi/drm_fourcc.h"
#include "util/log.h"
#include "util/macros.h"
#include "util/simple_mtx.h"
#include "util/u_atomic.h"
#include "util/u_memory.h"

static simple_mtx_t u_gralloc_mutex = SIMPLE_MTX_INITIALIZER;

static const struct u_grallocs {
   enum u_gralloc_type type;
   struct u_gralloc *(*create)();
} u_grallocs[] = {
   /* Prefer the CrOS API as it is significantly faster than IMapper4 */
   {.type = U_GRALLOC_TYPE_CROS, .create = u_gralloc_cros_api_create},
#ifdef USE_IMAPPER4_METADATA_API
   {.type = U_GRALLOC_TYPE_GRALLOC4, .create = u_gralloc_imapper_api_create},
#endif /* USE_IMAPPER4_METADATA_API */
   {.type = U_GRALLOC_TYPE_LIBDRM, .create = u_gralloc_libdrm_create},
   {.type = U_GRALLOC_TYPE_QCOM, .create = u_gralloc_qcom_create},
   {.type = U_GRALLOC_TYPE_FALLBACK, .create = u_gralloc_fallback_create},
};

static struct u_gralloc_cache {
   struct u_gralloc *u_gralloc;
   int refcount;
} u_gralloc_cache[U_GRALLOC_TYPE_COUNT] = {0};

struct u_gralloc *
u_gralloc_create(enum u_gralloc_type type)
{
   struct u_gralloc *out_gralloc = NULL;

   simple_mtx_lock(&u_gralloc_mutex);

   if (u_gralloc_cache[type].u_gralloc != NULL) {
      u_gralloc_cache[type].refcount++;
      out_gralloc = u_gralloc_cache[type].u_gralloc;
      goto out;
   }

   for (int i = 0; i < ARRAY_SIZE(u_grallocs); i++) {
      if (u_grallocs[i].type != type && type != U_GRALLOC_TYPE_AUTO)
         continue;

      u_gralloc_cache[type].u_gralloc = u_grallocs[i].create();
      if (u_gralloc_cache[type].u_gralloc) {
         assert(u_gralloc_cache[type].u_gralloc->ops.get_buffer_basic_info);
         assert(u_gralloc_cache[type].u_gralloc->ops.destroy);

         u_gralloc_cache[type].u_gralloc->type = u_grallocs[i].type;
         u_gralloc_cache[type].refcount = 1;

         out_gralloc = u_gralloc_cache[type].u_gralloc;
         goto out;
      }
   }

out:
   simple_mtx_unlock(&u_gralloc_mutex);

   return out_gralloc;
}

void
u_gralloc_destroy(struct u_gralloc **gralloc)
{
   int i;

   if (*gralloc == NULL)
      return;

   simple_mtx_lock(&u_gralloc_mutex);

   for (i = 0; i < ARRAY_SIZE(u_gralloc_cache); i++) {
      if (u_gralloc_cache[i].u_gralloc == *gralloc) {
         u_gralloc_cache[i].refcount--;
         if (u_gralloc_cache[i].refcount == 0) {
            u_gralloc_cache[i].u_gralloc->ops.destroy(
               u_gralloc_cache[i].u_gralloc);
            u_gralloc_cache[i].u_gralloc = NULL;
         }
         break;
      }
   }

   simple_mtx_unlock(&u_gralloc_mutex);

   assert(i < ARRAY_SIZE(u_grallocs));

   *gralloc = NULL;
}


/* minigbm gralloc5 on TB371FC uses the CrOS wire handle, but the matching
 * gralloc0 module is absent. Read only validated linear 8-bit YUV handles;
 * keep every existing allocator path for all other buffers.
 * Layout: minigbm cros_gralloc/cros_gralloc_handle.h.
 */
struct tb371fc_cros_yuv_handle {
   int32_t version, num_fds, num_ints;
   int32_t fds[5];
   uint32_t strides[4], offsets[4], sizes[4];
   uint32_t id, width, height, fourcc, tiling;
   uint64_t modifier, use_flags;
   uint32_t magic, pixel_stride;
   int32_t droid_format;
   int64_t usage;
   uint32_t num_planes;
   uint64_t reserved_region_size, total_size;
} __attribute__((packed));

static bool
tb371fc_cros_linear_yuv(struct u_gralloc_buffer_handle *hnd,
                        struct u_gralloc_buffer_basic_info *out)
{
   const uint32_t yvu420 = 0x32315659, nv12 = 0x3231564e;
   /* minigbm internal YVU420_ANDROID is fourcc(9,9,9,7). */
   const uint32_t yvu_android = 0x37393939;
   const struct tb371fc_cros_yuv_handle *h = (const void *)hnd->handle;
   const int words = (sizeof(*h) - 3 * sizeof(int32_t)) / sizeof(int32_t);
   if (!h || (hnd->hal_format != yvu420 && hnd->hal_format != 0x23) ||
       h->version != 3 * sizeof(int32_t) || h->num_fds < 2 ||
       h->num_fds > 4 || h->num_ints != words - h->num_fds ||
       h->magic != 0xABCDDCBA || h->modifier != 0 ||
       h->width == 0 || h->height == 0 || h->width > 16384 || h->height > 16384 ||
       h->droid_format != hnd->hal_format ||
       (h->fourcc != yvu420 && h->fourcc != yvu_android && h->fourcc != nv12))
      return false;

   const unsigned n = h->fourcc == nv12 ? 2 : 3;
   if (h->num_planes != n ||
       h->num_fds != n + (h->reserved_region_size != 0) ||
       (hnd->hal_format == yvu420 && n != 3) ||
       (n == 2 && ((h->width | h->height) & 1)))
      return false;

   for (unsigned i = 0; i < n; i++) {
      const uint32_t rows = i ? (h->height + 1) / 2 : h->height;
      const uint32_t cols = i && n == 3 ? (h->width + 1) / 2 : h->width;
      if (h->fds[i] < 0 || h->strides[i] < cols ||
          h->strides[i] > 65536 || h->offsets[i] > INT32_MAX ||
          (uint64_t)h->strides[i] * (rows - 1) + cols > h->sizes[i] ||
          (uint64_t)h->offsets[i] + h->sizes[i] > h->total_size)
         return false;
      out->fds[i] = h->fds[i];
      out->offsets[i] = h->offsets[i];
      out->strides[i] = h->strides[i];
   }
   out->drm_fourcc = n == 3 ? yvu420 : nv12;
   out->modifier = 0;
   out->num_planes = n;
   return true;
}

int
u_gralloc_get_buffer_basic_info(struct u_gralloc *gralloc,
                                struct u_gralloc_buffer_handle *hnd,
                                struct u_gralloc_buffer_basic_info *out)
{
   struct u_gralloc_buffer_basic_info info = {0};
   int ret;

   if (tb371fc_cros_linear_yuv(hnd, &info)) {
      *out = info;
      return 0;
   }

   ret = gralloc->ops.get_buffer_basic_info(gralloc, hnd, &info);

   if (ret)
      return ret;

   *out = info;

   return 0;
}

int
u_gralloc_get_buffer_color_info(struct u_gralloc *gralloc,
                                struct u_gralloc_buffer_handle *hnd,
                                struct u_gralloc_buffer_color_info *out)
{
   if (gralloc->ops.get_buffer_color_info)
      return gralloc->ops.get_buffer_color_info(gralloc, hnd, out);

   *out = (struct u_gralloc_buffer_color_info){
      .yuv_color_space = __DRI_YUV_COLOR_SPACE_ITU_REC601,
      .sample_range = __DRI_YUV_NARROW_RANGE,
      .horizontal_siting = __DRI_YUV_CHROMA_SITING_0_5,
      .vertical_siting = __DRI_YUV_CHROMA_SITING_0_5,
   };

   return 0;
}

int
u_gralloc_get_front_rendering_usage(struct u_gralloc *gralloc,
                                    uint64_t *out_usage)
{
   if (!gralloc->ops.get_front_rendering_usage)
      return -ENOTSUP;

   return gralloc->ops.get_front_rendering_usage(gralloc, out_usage);
}

int
u_gralloc_get_type(struct u_gralloc *gralloc)
{
   return gralloc->type;
}
