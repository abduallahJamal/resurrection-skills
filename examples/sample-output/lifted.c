/* Decompiled by ExportFunctions.java — DO NOT SHIP AS-IS. */
/* Clean into compilable C, then prove with resurrect.py. */


int __cdecl calc_add(int param_1,int param_2)

{
                    /* 0x1000  1  calc_add */
  return param_1 + param_2;
}




int __cdecl calc_clamp(int param_1,int param_2,int param_3)

{
                    /* 0x1010  2  calc_clamp */
  if (param_1 < param_3) {
    param_3 = param_1;
  }
  if (param_1 < param_2) {
    param_3 = param_2;
  }
  return param_3;
}




int __cdecl calc_tax(int param_1,int param_2)

{
  undefined1 auVar1 [16];
  
                    /* 0x1030  6  calc_tax */
  auVar1 = SEXT816((longlong)param_2 * (longlong)param_1 + 5000) * SEXT816(0x346dc5d63886594b);
  return (int)(auVar1._8_8_ >> 0xb) - (auVar1._12_4_ >> 0x1f);
}




int __cdecl calc_strlen(char *param_1)

{
  int iVar1;
  ulong64 uVar2;
  
                    /* 0x1060  5  calc_strlen */
  if (param_1 == (char *)0x0) {
    iVar1 = -1;
  }
  else {
    uVar2 = strlen(param_1);
    iVar1 = (int)uVar2;
  }
  return iVar1;
}




double __cdecl calc_hypot2(double param_1,double param_2)

{
                    /* 0x1090  3  calc_hypot2 */
  return param_1 * param_1 + param_2 * param_2;
}




uint __cdecl calc_mix(uint param_1)

{
  uint uVar1;
  
                    /* 0x10b0  4  calc_mix */
  uVar1 = (param_1 >> 0x10 ^ param_1) * 0x7feb352d;
  uVar1 = (uVar1 >> 0xf ^ uVar1) * -0x7b935975;
  return uVar1 >> 0x10 ^ uVar1;
}



