import pathlib,sys
root=pathlib.Path(sys.argv[1])
def patch(path,old,new):
 p=root/path;s=p.read_text()
 if s.count(old)!=1:raise RuntimeError("v1.3 marker mismatch: "+old)
 p.write_text(s.replace(old,new,1))
patch("core/ui/ui_nav.h","\tSCR_COUNT\n","\tSCR_FF_TG, SCR_COUNT\n")
menu=r'''
/* Independent talkgroups: bounded pages; favourites and recent selections in RAM. */
#define FF_PAGE 24
#define FF_SHORT 8
static uint16_t ff_slots[FF_PAGE],ff_n,ff_start;
static uint16_t ff_fav[3][FF_SHORT],ff_recent[3][FF_SHORT];
static unsigned ff_mode(void)
{
 switch(ui_view()->ch.mode){
 case RADIO_MODE_DMR:return 1;
#if CONFIG_NXDN
 case RADIO_MODE_NXDN:return 2;
#endif
#if CONFIG_P25
 case RADIO_MODE_P25:return ui_view()->ch.kind==CODEPLUG_KIND_P25_TRUNK?0:3;
#endif
 default:return 0;
 }
}
static unsigned ff_active;
static uint8_t ff_kind;
static void ff_fill(uint16_t start)
{
 ff_start=start;ff_n=0;
 if(ff_active!=ff_mode()||!ff_active)return;
 if(!ff_kind)ff_n=codeplug_ff12_page(ff_active,start,ff_slots,FF_PAGE);
 else {
  uint16_t *list=ff_kind==1?ff_fav[ff_active-1]:ff_recent[ff_active-1];
  for(unsigned i=0;i<FF_SHORT;i++)if(list[i])ff_slots[ff_n++]=list[i];
 }
}
static void ff_enter(void){ff_active=ff_mode();ff_kind=0;ff_fill(1);}
static uint16_t ff_count(void){return 4+ff_n;}
static const char *ff_title(void){return ff_active==1?"DMR talkgroups":ff_active==2?"NXDN talkgroups":"P25 talkgroups";}
static bool ff_record(uint16_t i,uint8_t raw[32])
{
 return i>=4&&i-4<ff_n&&ff_active==ff_mode()&&codeplug_ff12_get(1,ff_slots[i-4],raw)&&raw[20]==ff_active;
}
static void ff_item(uint16_t i,ui_item_t *it)
{
 if(i<4){
  const char *names[]={"Browse groups","Favourites","Recently selected","Next page"};
  str_copy(it->label,sizeof it->label,names[i]);return;
 }
 uint8_t r[32];if(!ff_record(i,r))return;
 memcpy(it->label,r,16);it->label[16]=0;
 sbuf_t b;sb_init(&b,it->value,sizeof it->value);
 sb_u32(&b,(uint32_t)r[16]|(uint32_t)r[17]<<8|(uint32_t)r[18]<<16|(uint32_t)r[19]<<24,1);
}
static void ff_remember(uint16_t *list,uint16_t slot)
{
 unsigned i=0;while(i<FF_SHORT&&list[i]!=slot)i++;
 if(i==FF_SHORT)i--;
 while(i){list[i]=list[i-1];i--;}list[0]=slot;
}
static void ff_select(uint16_t i,bool hold)
{
 if(!ff_active||ff_mode()!=ff_active){ui_pop();return;}
 if(i<4){
  if(i==3){if(!ff_kind&&ff_n==FF_PAGE&&ff_slots[ff_n-1]<10000)ff_fill(ff_slots[ff_n-1]+1);else ff_fill(1);}
  else {ff_kind=i;ff_fill(1);}
  ui_frame()->focus=0;ui_frame()->top=0;ui_dirty();return;
 }
 uint8_t r[32];if(!ff_record(i,r))return;
 uint16_t slot=ff_slots[i-4];
 if(hold){
  uint16_t *list=ff_fav[ff_active-1];unsigned k=0;while(k<FF_SHORT&&list[k]!=slot)k++;
  if(k<FF_SHORT){for(;k+1<FF_SHORT;k++)list[k]=list[k+1];list[FF_SHORT-1]=0;ui_toast("Favourite removed");}
  else {ff_remember(list,slot);ui_toast("Favourite added");}
  if(ff_kind==1){ff_fill(1);ui_frame()->focus=0;ui_frame()->top=0;}ui_dirty();return;
 }
 uint32_t id=(uint32_t)r[16]|(uint32_t)r[17]<<8|(uint32_t)r[18]<<16|(uint32_t)r[19]<<24;
 if(ff_active==1){
  ui_target_t t={0};t.id=id;t.group=true;memcpy(t.name,r,16);t.name[16]=0;
  ff_remember(ff_recent[ff_active-1],slot);ui_talk(&t,false);
 }else {
#if CONFIG_P25 || CONFIG_NXDN
  if(ui_svc_air_target(id)){ff_remember(ff_recent[ff_active-1],slot);ui_go_home();ui_toast("Talkgroup selected");}
  else ui_toast("Destination unavailable");
#endif
 }
}
static const ui_scr_def_t ff_tg_screen={
 .name="ff-talkgroups",.flags=SF_LIST|SF_FIELD,.title=ff_title,.count=ff_count,.item=ff_item,.select=ff_select,.enter=ff_enter
};
'''
patch("core/ui/ui_menus.c","static const ui_scr_def_t picker_screen = {",menu+"\nstatic const ui_scr_def_t picker_screen = {")
patch("core/ui/ui_menus.c","[SCR_PICKER] = &picker_screen,","[SCR_FF_TG] = &ff_tg_screen, [SCR_PICKER] = &picker_screen,")
# Add a separate browse row after the existing DMR picker options.
patch("core/ui/ui_menus.c","n_picks + 1u + PICK_CONTACTS","n_picks + 2u + PICK_CONTACTS")
patch("core/ui/ui_menus.c","static void picker_item(uint16_t i, ui_item_t *it)\n{","static void picker_item(uint16_t i, ui_item_t *it)\n{\n if(i==n_picks+1u+PICK_CONTACTS){str_copy(it->label,sizeof it->label,\"Talkgroup bank\");return;}")
patch("core/ui/ui_menus.c","static void picker_select(uint16_t i, bool hold)\n{","static void picker_select(uint16_t i, bool hold)\n{\n if(i==n_picks+1u+PICK_CONTACTS){ui_push(SCR_FF_TG,0);return;}")
# P25/NXDN retain the original numeric quick editor; long # opens the independent bank.
p=root/"core/ui/ui_app.c";s=p.read_text()
a="if (ev->action == ACT_CONTEXT && ev->gesture == GESTURE_LONG) {"
if s.count(a)!=1:raise RuntimeError("v1.3 context marker")
s=s.replace(a,a+'''
#if CONFIG_P25 || CONFIG_NXDN
        if (view->ch.mode == RADIO_MODE_P25 || view->ch.mode == RADIO_MODE_NXDN) {
            if (stack[sp].scr != SCR_FF_TG) ui_push(SCR_FF_TG,0);
            return;
        }
#endif
''',1);p.write_text(s)

# Host UI uses an independent service stub, not the physical codeplug backend.
# Provide deterministic synthetic records for the simulator and UI regression tests.
p=root/"core/ui/ui_svc_stub.c"
s=p.read_text()
s+=r'''
/* FF12 synthetic fallback. Strong physical codeplug symbols override these on the MCU. */
 #include <string.h>
static const struct {unsigned mode;uint32_t id;const char *name;} ff12_mock[]={
 {1,91,"Worldwide"},{1,505,"Australia"},{2,65000,"NXDN sample"},{3,10100,"P25 sample"}
};
WEAK unsigned codeplug_ff12_page(unsigned mode,uint16_t start,uint16_t *slots,unsigned cap)
{
 unsigned n=0;
 for(unsigned i=0;i<sizeof ff12_mock/sizeof ff12_mock[0]&&n<cap;i++)
  if(i+1>=start&&ff12_mock[i].mode==mode)slots[n++]=(uint16_t)(i+1);
 return n;
}
WEAK bool codeplug_ff12_get(unsigned bank,uint16_t slot,uint8_t raw[32])
{
 if(bank!=1||!slot||slot>sizeof ff12_mock/sizeof ff12_mock[0])return false;
 unsigned i=slot-1;
 memset(raw,0,32);memcpy(raw,ff12_mock[i].name,strlen(ff12_mock[i].name));
 for(unsigned k=0;k<4;k++)raw[16+k]=(uint8_t)(ff12_mock[i].id>>(8*k));
 raw[20]=(uint8_t)ff12_mock[i].mode;return true;
}
'''
p.write_text(s)
