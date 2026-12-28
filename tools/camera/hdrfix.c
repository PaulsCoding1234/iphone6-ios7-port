/* Taken unchanged from Skeuse's skeuse_camfix.c (Copyright (C) 2026 KiwiOnGit, GPL-2.0-or-later); only this part is needed on the iPhone 6.
 * HDR.videoprocessor's OpenGLWrapper reads GL limits into heap fields only when a GL context exists; with none they stay uninitialised
 * and `new float[n]` throws bad_alloc, killing mediaserverd. When that plug-in loads, point its operator new/new[] symbol pointers at a
 * zeroing allocator (no interposing, so nothing else in the process is touched). */
#include <stdint.h>
#include <string.h>
#include <stdlib.h>
#include <dlfcn.h>
#include <mach-o/loader.h>
#include <mach-o/nlist.h>
extern void _dyld_register_func_for_add_image(void (*)(const struct mach_header *, intptr_t));
static void *znw(unsigned long n) { return calloc(1, n ? n : 1); }

static void patch(const struct mach_header *mh, intptr_t slide) {
    const struct load_command *lc = (const void *)((const char *)mh + sizeof(struct mach_header));
    const struct symtab_command *st = 0; const struct dysymtab_command *ds = 0; const struct segment_command *le = 0;
    for (uint32_t i = 0; i < mh->ncmds; i++, lc = (const void *)((const char *)lc + lc->cmdsize)) {
        if (lc->cmd == LC_SYMTAB) st = (const void *)lc;
        else if (lc->cmd == LC_DYSYMTAB) ds = (const void *)lc;
        else if (lc->cmd == LC_SEGMENT && !strcmp(((const struct segment_command *)lc)->segname, "__LINKEDIT")) le = (const void *)lc;
    }
    if (!st || !ds || !le) return;
    uintptr_t base = le->vmaddr + slide - le->fileoff;
    const struct nlist *syms = (const void *)(base + st->symoff); const char *strs = (const char *)(base + st->stroff);
    const uint32_t *ind = (const void *)(base + ds->indirectsymoff);
    lc = (const void *)((const char *)mh + sizeof(struct mach_header));
    for (uint32_t i = 0; i < mh->ncmds; i++, lc = (const void *)((const char *)lc + lc->cmdsize)) {
        if (lc->cmd != LC_SEGMENT) continue;
        const struct segment_command *sg = (const void *)lc; const struct section *s = (const void *)(sg + 1);
        for (uint32_t k = 0; k < sg->nsects; k++, s++) {
            uint32_t t = s->flags & SECTION_TYPE;
            if (t != S_LAZY_SYMBOL_POINTERS && t != S_NON_LAZY_SYMBOL_POINTERS) continue;
            void **p = (void **)(s->addr + slide);
            for (uint32_t j = 0; j < s->size / 4; j++) {
                uint32_t si = ind[s->reserved1 + j];
                if (si == INDIRECT_SYMBOL_LOCAL || si == INDIRECT_SYMBOL_ABS || si >= st->nsyms) continue;
                const char *nm = strs + syms[si].n_un.n_strx;
                if (!strcmp(nm, "__Znwj") || !strcmp(nm, "__Znaj") || !strcmp(nm, "__Znwm") || !strcmp(nm, "__Znam")) p[j] = (void *)znw;
            }
        }
    }
}
static void added(const struct mach_header *mh, intptr_t slide) {
    Dl_info di; if (!dladdr(mh, &di) || !di.dli_fname || !strstr(di.dli_fname, "HDR.videoprocessor")) return;
    patch(mh, slide);
}
__attribute__((constructor)) static void camfix_init(void) { _dyld_register_func_for_add_image(added); }
