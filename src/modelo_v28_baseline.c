/* degradacion_film_v19_martinez_abad.c - V19: MECANISMOS DE Martínez-Abad et al. 2016
   (Polym. Degrad. Stab. 132, 52-61) incorporados y calibrados vs experimental_real.csv.
   Muestra simulada = experimental: 10x10x0.2 mm -> malla 100x100x20 vóxeles, ISO 20200, 58 C, 41 d.

   Mecanismos del paper añadidos/activados sobre V18fix:
    1) EROSIÓN SUPERFICIAL como mecanismo dominante del PHBV (config_compost: surface_only 0->1).
       "microorganisms erode the polymer surface and gradually spread into the bulk".
    2) LIBERACIÓN LOCAL del TPU (cometab): el TPU disperso se pierde al erosionarse la matriz
       PHBV vecina (fragmentos <2mm). Sigue el frente => sin cascada temprana. Gate percolación.
    3) CO-DEGRADACIÓN GLOBAL tardía con GATE DURO de frente (pcf>RT_CODEG_GATE): completa el
       salto d34 de los blends sin filtración temprana en el interior.
    4) FRAGMENTACIÓN (RT_FRAG_RATE): rotura mecánica <2mm ~d28 (Fig.7), solo superficie.
    5) GATE DE PERCOLACIÓN (PHBV>RT_CODEG_THR=0.55): 60/40 co-degrada y completa; 50/50 queda
       fuera => meseta/subida lenta incompleta (~68% a 41d, "no tendency to plateau").
    6) HIDRÓLISIS LENTA del TPU puro -> ~8% a 41d (0/100).

   Calibración (5 semillas, 40 puntos): RMSE global = 6.37.
   Defaults ya fijados: surf_retard 4, surf_thr .45, surf_exp 1.5, collapse_accel 8, accel_thr .35,
     cometab .20, codeg_rate 1.2, codeg_pow 2.0, codeg_gate .85, tpu_collapse .28, prob_tpu .012,
     tpu_late_boost .06. Corre sin args extra: ./modelo -csv film_100.csv -days 41 -compost -phbv F -seed S
   -----------------------------------------------------------------------------------------------
   degradacion_film17g_v18.c - V18: ADAPTIVE COLLAPSE ACCELERATION
   Base: V17g + adaptive collapse rate that increases with degradation fraction
   Base: V17f (V17 + collapse rate retardation)
   
   V17g changes vs V17f:
     - Retardation REMOVED from Monod function (preserves d34 recovery)
     - Retardation ONLY in main loop collapse check
     - Added threshold: only retard if tpu_frac <= surf_thr
     - Added exponent: rate *= exp(-k * tpu_frac^n)
   
   Parameters:
     -surf_retard <k>   strength (default 0 = no retardation)
     -surf_exp <n>      exponent for tpu_frac^n (default 1.0)
     -surf_thr <t>      threshold: only retard if tpu_frac <= t (default 1.0)
   
   Best configs found:
     k=6 n=2 thr=0.35 → 70/30 d28=59.8 (target 58), 80/20 excellent
     k=4 n=2 thr=1.0  → 60/40 d28=37.7 (target 37) but d34 suffers
   
   Compilar: gcc -O2 -o degradacion_film17g.exe degradacion_film17g.c -lm
*/
#include <stdio.h>
#include <stdlib.h>
#define _USE_MATH_DEFINES   /* MSVC: habilita M_PI en math.h */
#include <math.h>
#include <string.h>
#include <time.h>

#ifndef M_PI
#define M_PI 3.14159265358979323846
#endif

/* =========== BMP WRITER =========== */
int writebmp(unsigned char **red, unsigned char **green, unsigned char **blue,
             const char *filename, int width, int height) {
    FILE *fp;
    int i, j, paddingsize, stride, filesize;
    unsigned char bmpfileheader[14] = {'B','M',0,0,0,0,0,0,0,0,54,0,0,0};
    unsigned char bmpinfoheader[40] = {40,0,0,0,0,0,0,0,0,0,0,0,1,0,24,0};
    unsigned char bmppad[3] = {0,0,0};
    paddingsize = (4 - (width * 3) % 4) % 4;
    stride = width * 3 + paddingsize;
    filesize = 54 + stride * height;
    bmpfileheader[2]=(unsigned char)(filesize); bmpfileheader[3]=(unsigned char)(filesize>>8);
    bmpfileheader[4]=(unsigned char)(filesize>>16); bmpfileheader[5]=(unsigned char)(filesize>>24);
    bmpinfoheader[4]=(unsigned char)(width); bmpinfoheader[5]=(unsigned char)(width>>8);
    bmpinfoheader[6]=(unsigned char)(width>>16); bmpinfoheader[7]=(unsigned char)(width>>24);
    bmpinfoheader[8]=(unsigned char)(height); bmpinfoheader[9]=(unsigned char)(height>>8);
    bmpinfoheader[10]=(unsigned char)(height>>16); bmpinfoheader[11]=(unsigned char)(height>>24);
    fp = fopen(filename, "wb");
    if (!fp) return 0;
    fwrite(bmpfileheader,1,14,fp); fwrite(bmpinfoheader,1,40,fp);
    for (j=height-1; j>=0; j--) {
        for (i=0; i<width; i++) {
            unsigned char px[3]; px[0]=blue[i][j]; px[1]=green[i][j]; px[2]=red[i][j];
            fwrite(px,1,3,fp);
        }
        fwrite(bmppad,1,paddingsize,fp);
    }
    fclose(fp); return 1;
}

/* =========== RNG (ran3 de Numerical Recipes) =========== */
#define MBIG 1000000000
#define MSEED 161803398
#define MZ 0
#define FAC (1.0/MBIG)

/* =========== CONSTANTES DE MATERIAL =========== */
#define MAT_PHBV 1
#define MAT_TPU  2

/* =========== PARÁMETROS CINÉTICOS (calibrados V14-V16) =========== */
#define YIELD_PHBV          0.25
#define MU_MAX_TPU_DEF      0.35
#define KS_TPU              0.8
#define YIELD_TPU           0.005
#define MU_MAX_PHBV_DEF     1.55
#define KS_PHBV_DEF         0.35
#define CAPACIDAD_CARGA_DEF 1.0
#define BIOMASA_INICIAL_DEF 8e-10
#define MC_AMPLIFICATION_DEF 20.0
#define PROB_DEGRAD_TPU_DEF 0.0035  /* V18fix: calibrado con lag_tpu=15 steep=2.0 */
#define DELTA_T_DIAS        0.160000
#define MUERTE_BASAL        0.0003
#define PENDIENTE_CARGA     4.0
#define PUNTO_MEDIO_CARGA   0.85
#define UMBRAL_SUSTRATO_BASAL 0.25
#define EXPONENTE_MORF_DEF  1.2
#define LAG_TRANSITION_STEEP_DEF 0.01
#define SUBSTRATE_COLLAPSE_THR_DEF  0.50
#define SUBSTRATE_COLLAPSE_RATE_DEF 0.95
#define SUBSTRATE_COLLAPSE_MIN_BIO  0.01
#define TPU_INHERIT_WEIGHT_DEF      0.05
#define COMETAB_FACTOR_DEF          0.0
#define TPU_COLLAPSE_RATE_DEF       0.11   /* V18fix calibrado: 60/40 plateau ~68% d41 */
#define TPU_CODEG_RATE_DEF          0.11
#define ENZYME_DECAY_DEF            0.95

/* =========== PARÁMETROS SIMULACIÓN =========== */
#define DEFAULT_MCS     231
#define MAX_SIZE        500
#define COS30           0.8660254
#define VOXEL_SCALE     4
#define REPORT_FREQUENCY 5
#define STATE_DECREMENT  10
#define STATE_DECREMENT_TPU_DEF 128

/* =========== V17: RSA =========== */
#define RSA_MAX_ATTEMPTS    2000000
#define RSA_MIN_SEPARATION  1
#define MAX_DOMAINS         5000
#define N_WAVES             8

/* =========== CTMI =========== */
#define T_MIN  5.0
#define T_OPT  58.0
#define T_MAX  70.0

/* =========== TIPOS =========== */
typedef enum { ENV_WATER, ENV_AIR, ENV_COMPOST } EnvironmentType;

typedef struct {
    EnvironmentType type; char name[100];
    double temperature, pH, humidity, diffusion_coef, rate_multiplier;
    int surface_only; double time_scale_days;
} Environment;

typedef struct { int x,y,z; double valor; } VoxelData;
typedef struct { double cx,cy,cz,radius; int n_voxels; } TPUDomain;

/* Tabla morfológica (de Martínez-Abad 2016 + Samaniego-Aguilar 2022) */
typedef struct {
    double phbv_frac, d_mean_um;
    double rsa_r_mean, rsa_r_sigma, rsa_r_min, rsa_r_max;
    int cocontinuous;
} MorphConfig;

static MorphConfig morph_table[] = {
    /* phbv  d_um  r_mean sigma r_min r_max cocont */
    /* Scaled for 100x100x20 grid: SEM domain sizes (Samaniego-Aguilar 2022) */
    { 0.95,  0.9,  2.0,  0.4,  1.0,  4.0,  0 },
    { 0.90,  1.0,  2.5,  0.4,  1.5,  5.0,  0 },
    { 0.80,  2.4,  3.5,  0.5,  2.0,  6.5,  0 },
    { 0.70,  3.6,  4.5,  0.5,  2.5,  8.0,  0 },
    { 0.60,  3.0,  5.0,  0.6,  3.0,  9.0,  0 },
    { 0.50,  0.0,  6.0,  0.6,  3.5, 10.0,  1 },
};
#define N_MORPH_CONFIGS 6

/* =========== VARIABLES GLOBALES =========== */
double ran3(long *idum);
long idum = -12345;
Environment current_env;
double DIAS_TRANSCURRIDOS = 0.0;

/* Runtime calibrables */
double RT_MU_MAX_PHBV=MU_MAX_PHBV_DEF, RT_KS_PHBV=KS_PHBV_DEF;
double RT_YIELD_PHBV=YIELD_PHBV, RT_CAPACIDAD_CARGA=CAPACIDAD_CARGA_DEF;
double RT_EXP_MORF=EXPONENTE_MORF_DEF, RT_LAG_STEEPNESS=0.3;
double RT_PHBV_FRACTION=1.0, RT_MC_AMP=MC_AMPLIFICATION_DEF;
double RT_MU_MAX_TPU=MU_MAX_TPU_DEF, RT_PROB_DEGRAD_TPU=0.012;
double RT_BIOMASA_INICIAL=BIOMASA_INICIAL_DEF;
long RT_SEED=0; int RT_SEED_PROVIDED=0;
double RT_LAG_TIME_PHBV_PURO=18.0, RT_LAG_TIME_PHBV_MIN=18.0, RT_LAG_TIME_TPU=15.0;
double RT_LAG_STEEP_TPU=2.0;  /* V18fix: steepness of TPU lag sigmoid */
double RT_LAG_TRANSITION_STEEP=LAG_TRANSITION_STEEP_DEF;
double RT_S_COLLAPSE_THR=SUBSTRATE_COLLAPSE_THR_DEF;
double RT_S_COLLAPSE_RATE=SUBSTRATE_COLLAPSE_RATE_DEF;
double RT_S_COLLAPSE_MIN_BIO=SUBSTRATE_COLLAPSE_MIN_BIO;
double RT_TPU_INHERIT=TPU_INHERIT_WEIGHT_DEF;
double RT_DIFF_CROSS=0.1, RT_ENV_COL=0.0, RT_COMETAB=0.20;
double RT_TPU_COLLAPSE_RATE=0.28;
double RT_TPU_CODEG_RATE=1.2;
double RT_ENZYME_DECAY=ENZYME_DECAY_DEF;
double RT_MONOD_COLLAPSE_RATE=-1.0;  /* -1 = use RT_S_COLLAPSE_RATE */
double RT_COLLAPSE_ACCEL=32.0;
double RT_COLLAPSE_ACCEL_EXP=2.0;
double RT_PURE_ACCEL_SCALE=0.25; /* V22: escala collapse_accel SOLO para PHBV puro (PHBV_FRACTION>=1). <1 frena la compleccion del 100/0; no toca ningun blend. */
double RT_PURE_COLLAPSE_SCALE=0.737; /* V24: escala tasa colapso base del PHBV puro (PHBV_FRACTION>=1). <1 baja d28 del 100/0. */
double RT_COLLAPSE_ACCEL_THR=0.35;  /* V18: only accelerate above this degradation fraction */  /* V18: exponent for acceleration curve */  /* V18: collapse rate acceleration with degradation */
double RT_LOWTPU_ACCEL_THR=0.48; /* V26: (obsoleto, sustituido por rampa V27; -1=off) */
double RT_LOWTPU_MAX=0.25;
double RT_ACCEL_THR_HI=0.50;    /* V27: rampa lineal accel_thr(tpu_frac)=HI - SLOPE*tpu_frac para blends pleno. -1=off */
double RT_ACCEL_THR_SLOPE=0.375;  /* V27: pendiente de la rampa */
double RT_SURF_RETARD=4.0;  /* V17g: collapse rate retardation strength */
double RT_SURF_EXP=1.5;     /* V17g: exponent for tpu_frac^n */
double RT_SURF_RELEASE_PCF=0.85;   /* V23: si pcf>este umbral, se libera el retard de la cola (default 1.0=nunca) */
double RT_SURF_RELEASE_SCALE=0.0; /* V23: escala del retard cuando pcf>release_pcf (0=release total) */
double RT_SURF_RELEASE_TPU_MIN=0.15; /* V23: solo libera si tpu_frac>=este valor (protege 90/10,95/5) */
double RT_SURF_THR=0.38;     /* V17g: threshold - only retard if tpu_frac <= thr (V21: 0.45->0.38, libera cola PHBV del 60/40; unico comp con tpu_frac en (0.38,0.45]) */
double RT_CODEG_THR=0.55;   /* V19: percolation gate; PHBV>0.55 co-degrades TPU (60/40 IN, 50/50 OUT) */
double RT_CODEG_THR_LO=0.45; /* V20: soft percolation lower bound; perc ramps 0..1 in [THR_LO,THR_THR].
                                THR_LO=THR => hard gate (V19 behaviour). THR_LO<THR => 50/50 partial. */
double RT_PERC_SAT=0.85;      /* V20: saturation cap on partial co-degradation (fraction of TPU reachable
                                at the percolation point; <1 keeps 50/50 incomplete -> plateau ~68%). */
double RT_CODEG_POW=2.0;    /* V19: front-advance gating exponent on codeg (>1 delays onset, sharpens late) */
double RT_CODEG_RC=3.0;     /* V21: co-substrate ratio scale; sc=min(rat/rc,1). Lower -> boosts low-rat blends (60/40 rat=1.5, 70/30 rat=2.33). Selective: high blends saturated at sc=1. */
double RT_FRAG_RATE=0.0;    /* V19: fragmentation burst rate (sample breaks <2mm ~d28, Martinez-Abad Fig7) */
double RT_FRAG_THR=0.40;    /* V19: total-degradation threshold to trigger fragmentation */
double RT_CODEG_GATE=0.85;   /* V19: hard pcf gate; global codeg is exactly 0 until front advances past this */
double RT_LATE_ONSET=0.85;  /* V19 */
double RT_TPU_PCF_FLOOR=0.05; /* V18fix: min floor for (1-pcf) in TPU collapse */
double RT_TPU_LATE_BOOST=0.06; /* V18fix: late TPU boost when pcf>=0.90 (PHBV almost gone) */
double RT_PARTIAL_LATE_SCALE=1.0;   /* V20: scale on late TPU boost in partial regime (perc in (0,1)); 0=off.
                                       Kills the SUSTAINED overshoot driver for 50/50, keeps blends intact. */
double RT_PARTIAL_COMETAB_SCALE=1.0;/* V20: scale on cometab in partial regime (perc in (0,1)); >1 reinforces
                                       the front-coupled (self-limiting) mechanism -> natural plateau. */
double RT_PARTIAL_CODEG_SCALE=1.0;  /* V20: scale on GLOBAL codeg in partial regime (perc in (0,1)); this is the
                                       real SUSTAINED creep driver for 50/50. 0=off -> plateau carried by cometab. */
double RT_PARTIAL_CODEG_HICUT=0.94;  /* V20: upper pcf cutoff for global codeg in partial regime. codeg fires only
                                       while pcf<HICUT; once PHBV essentially gone the remaining reachable TPU
                                       freezes -> hard plateau. 1.0 = no cutoff (creeps to d41). */
double RT_TRAP_COLLAPSE_SCALE=0.0;  /* V20: scale on TPU collapse rate for TRAPPED (unreachable) voxels in partial
                                       regime. <1 makes trapped TPU ~inert (only base hydrolysis) -> hard plateau.
                                       1.0 = V19 behaviour (collapse leaks onto trapped TPU, no true plateau). */
int RT_STATE_DEC_TPU=STATE_DECREMENT_TPU_DEF;
double RT_RSA_RMEAN=0.0, RT_RSA_SIGMA=0.0; /* 0=auto from table */
int RT_RSA_COCONT=-1; /* -1=auto */
int RT_EXPORT_MORPH=0;

/* =========== FUNCIONES BASE =========== */

double calcular_factor_temperatura(double T) {
    if (T<=T_MIN||T>=T_MAX) return 0.0;
    double num=(T-T_MAX)*pow(T-T_MIN,2);
    double den=(T_OPT-T_MIN)*((T_OPT-T_MIN)*(T-T_OPT)-(T_OPT-T_MAX)*(T_OPT+T_MIN-2.0*T));
    if (den==0) return 0.0;
    double f=num/den;
    return (f>1.0)?1.0:(f<0.0?0.0:f);
}

void config_agua(Environment *e) {
    strcpy(e->name,"PBS pH 7.4, 37C"); e->type=ENV_WATER;
    e->temperature=37; e->pH=7.4; e->humidity=100;
    e->diffusion_coef=0.1; e->rate_multiplier=1; e->surface_only=0; e->time_scale_days=0.1733;
}
void config_aire(Environment *e, double HR) {
    sprintf(e->name,"Aire %.0f%% HR, 25C",HR); e->type=ENV_AIR;
    e->temperature=25; e->pH=7; e->humidity=HR;
    e->diffusion_coef=0.005; e->rate_multiplier=0.05; e->surface_only=1; e->time_scale_days=0.1733;
}
void config_compost(Environment *e) {
    strcpy(e->name,"Compost 58C, pH 7.0"); e->type=ENV_COMPOST;
    e->temperature=58; e->pH=7; e->humidity=60;
    e->diffusion_coef=0.15; e->rate_multiplier=1; e->surface_only=1; e->time_scale_days=0.1733;
}

int es_superficie(int ***v, int x, int y, int z, int sx, int sy, int sz) {
    if (x==0||x==sx-1||y==0||y==sy-1||z==0||z==sz-1) return 1;
    if (v[x-1][y][z]==0||v[x+1][y][z]==0||v[x][y-1][z]==0||
        v[x][y+1][z]==0||v[x][y][z-1]==0||v[x][y][z+1]==0) return 1;
    return 0;
}

double ran3(long *idum) {
    static int inext,inextp; static long ma[56]; static int iff=0;
    long mj,mk; int i,ii,k;
    if (*idum<0||iff==0) {
        iff=1; mj=MSEED-(*idum<0?-*idum:*idum); mj%=MBIG; ma[55]=mj; mk=1;
        for(i=1;i<=54;i++){ii=(21*i)%55;ma[ii]=mk;mk=mj-mk;if(mk<MZ)mk+=MBIG;mj=ma[ii];}
        for(k=1;k<=4;k++) for(i=1;i<=55;i++){ma[i]-=ma[1+(i+30)%55];if(ma[i]<MZ)ma[i]+=MBIG;}
        inext=0;inextp=31;*idum=1;
    }
    if(++inext==56)inext=1; if(++inextp==56)inextp=1;
    mj=ma[inext]-ma[inextp]; if(mj<MZ)mj+=MBIG; ma[inext]=mj;
    return mj*FAC;
}

double ran3_normal(long *s, double mu, double sigma) {
    double u1=ran3(s), u2=ran3(s);
    if(u1<1e-10) u1=1e-10;
    return mu + sigma * sqrt(-2.0*log(u1)) * cos(2.0*M_PI*u2);
}

double ran3_lognormal(long *s, double mu_ln, double sigma_ln) {
    return exp(ran3_normal(s, mu_ln, sigma_ln));
}

double mcs_to_days(long mcs) { return (double)mcs * DELTA_T_DIAS; }

/* =========== V17: MORFOLOGÍA RSA =========== */

MorphConfig get_morph_config(double phbv_frac) {
    int best=0; double bd=fabs(morph_table[0].phbv_frac-phbv_frac);
    for(int i=1;i<N_MORPH_CONFIGS;i++){
        double d=fabs(morph_table[i].phbv_frac-phbv_frac);
        if(d<bd){bd=d;best=i;}
    }
    MorphConfig mc=morph_table[best];
    if(RT_RSA_RMEAN>0.1) mc.rsa_r_mean=RT_RSA_RMEAN;
    if(RT_RSA_SIGMA>0.01) mc.rsa_r_sigma=RT_RSA_SIGMA;
    if(RT_RSA_COCONT>=0) mc.cocontinuous=RT_RSA_COCONT;
    return mc;
}

void generar_cocontinua(int ***mat, int ***vox, int sx, int sy, int sz,
                        double phbv_frac, long *seed) {
    printf("  [V17] Generando morfologia co-continua...\n");
    double fx[N_WAVES],fy[N_WAVES],fz[N_WAVES],px[N_WAVES],py[N_WAVES],pz[N_WAVES],amp[N_WAVES];
    for(int w=0;w<N_WAVES;w++){
        fx[w]=0.05+ran3(seed)*0.3; fy[w]=0.05+ran3(seed)*0.3; fz[w]=0.05+ran3(seed)*0.3;
        px[w]=ran3(seed)*2*M_PI; py[w]=ran3(seed)*2*M_PI; pz[w]=ran3(seed)*2*M_PI;
        amp[w]=1.0/(1.0+w);
    }
    int total=0; int nv=sx*sy*sz;
    double *field=(double*)malloc(nv*sizeof(double));
    int idx=0;
    for(int i=0;i<sx;i++) for(int j=0;j<sy;j++) for(int k=0;k<sz;k++){
        if(vox[i][j][k]!=0){
            double v=0;
            for(int w=0;w<N_WAVES;w++)
                v+=amp[w]*sin(fx[w]*i+px[w])*sin(fy[w]*j+py[w])*sin(fz[w]*k+pz[w]);
            field[idx]=v; total++;
        } else field[idx]=0;
        idx++;
    }
    double vmin=1e30,vmax=-1e30;
    idx=0;
    for(int i=0;i<sx;i++) for(int j=0;j<sy;j++) for(int k=0;k<sz;k++){
        if(vox[i][j][k]!=0){if(field[idx]<vmin)vmin=field[idx];if(field[idx]>vmax)vmax=field[idx];}
        idx++;
    }
    double lo=vmin,hi=vmax,tpu_tf=1.0-phbv_frac;
    for(int it=0;it<50;it++){
        double mid=(lo+hi)/2; int cb=0; idx=0;
        for(int i=0;i<sx;i++) for(int j=0;j<sy;j++) for(int k=0;k<sz;k++){
            if(vox[i][j][k]!=0 && field[idx]<mid) cb++;
            idx++;
        }
        if((double)cb/total < tpu_tf) lo=mid; else hi=mid;
    }
    double thr=(lo+hi)/2; int ct=0,cp=0; idx=0;
    for(int i=0;i<sx;i++) for(int j=0;j<sy;j++) for(int k=0;k<sz;k++){
        if(vox[i][j][k]!=0){
            if(field[idx]<thr){mat[i][j][k]=MAT_TPU;ct++;}
            else{mat[i][j][k]=MAT_PHBV;cp++;}
        }
        idx++;
    }
    free(field);
    printf("  [V17] Co-continua: PHBV=%d (%.1f%%), TPU=%d (%.1f%%)\n",
           cp,100.0*cp/(cp+ct),ct,100.0*ct/(cp+ct));
}

int generar_sea_island_RSA(int ***mat, int ***vox, int sx, int sy, int sz,
                           double phbv_frac, long *seed) {
    double tpu_tf=1.0-phbv_frac;
    if(phbv_frac<0.01){ /* TPU puro */
        for(int i=0;i<sx;i++) for(int j=0;j<sy;j++) for(int k=0;k<sz;k++)
            if(vox[i][j][k]!=0) mat[i][j][k]=MAT_TPU;
        printf("  [V17] TPU puro\n"); return 0;
    }
    if(phbv_frac>0.99){ /* PHBV puro */
        for(int i=0;i<sx;i++) for(int j=0;j<sy;j++) for(int k=0;k<sz;k++)
            if(vox[i][j][k]!=0) mat[i][j][k]=MAT_PHBV;
        printf("  [V17] PHBV puro\n"); return 0;
    }
    MorphConfig mc=get_morph_config(phbv_frac);
    if(mc.cocontinuous||phbv_frac<=0.52){
        generar_cocontinua(mat,vox,sx,sy,sz,phbv_frac,seed); return -1;
    }
    printf("  [V17] RSA sea-island: TPU=%.0f%%, r_mean=%.2f, sigma=%.2f\n",
           tpu_tf*100, mc.rsa_r_mean, mc.rsa_r_sigma);
    
    /* Init todo PHBV */
    long total_pol=0;
    for(int i=0;i<sx;i++) for(int j=0;j<sy;j++) for(int k=0;k<sz;k++)
        if(vox[i][j][k]!=0){mat[i][j][k]=MAT_PHBV; total_pol++;}
    
    long target=(long)(total_pol*tpu_tf), current=0;
    double mu_ln=log(mc.rsa_r_mean)-0.5*mc.rsa_r_sigma*mc.rsa_r_sigma;
    double sigma_ln=mc.rsa_r_sigma;
    TPUDomain *doms=(TPUDomain*)malloc(MAX_DOMAINS*sizeof(TPUDomain));
    int nd=0, att=0, cfail=0;
    double rmean_eff=mc.rsa_r_mean;
    
    printf("  [V17] Target: %ld TPU voxeles de %ld\n", target, total_pol);
    
    while(current<target && att<RSA_MAX_ATTEMPTS && nd<MAX_DOMAINS){
        att++;
        double r=ran3_lognormal(seed,mu_ln,sigma_ln);
        if(r<mc.rsa_r_min) r=mc.rsa_r_min;
        if(r>mc.rsa_r_max) r=mc.rsa_r_max;
        long rem=target-current;
        double vs=(4.0/3.0)*M_PI*r*r*r;
        if(vs>rem*2.0 && rem>0){
            r=pow(rem*0.75/((4.0/3.0)*M_PI),1.0/3.0);
            if(r<1.0) r=1.0;
        }
        int ri=(int)ceil(r);
        double cx=ran3(seed)*(sx-2*ri)+ri;
        double cy=ran3(seed)*(sy-2*ri)+ri;
        double cz=ran3(seed)*sz; /* allow full z range for thin films */
        int icx=(int)cx, icy=(int)cy, icz=(int)cz;
        /* Relax Z constraint for thin film: domains can be truncated at surfaces */
        if(icx<ri||icx>=sx-ri||icy<ri||icy>=sy-ri) continue;
        if(icz<0||icz>=sz) continue; /* only reject if center is outside */
        
        int ov=0;
        for(int d=0;d<nd;d++){
            double dx=cx-doms[d].cx, dy=cy-doms[d].cy, dz=cz-doms[d].cz;
            if(sqrt(dx*dx+dy*dy+dz*dz) < r+doms[d].radius+RSA_MIN_SEPARATION){ov=1;break;}
        }
        if(ov){
            cfail++;
            if(cfail>1000 && rmean_eff>1.1){
                rmean_eff*=0.95;
                mu_ln=log(rmean_eff)-0.5*sigma_ln*sigma_ln;
                cfail=0;
            }
            continue;
        }
        int placed=0;
        for(int di=-ri;di<=ri;di++) for(int dj=-ri;dj<=ri;dj++) for(int dk=-ri;dk<=ri;dk++){
            if((double)(di*di+dj*dj+dk*dk)<=r*r){
                int xi=icx+di, yj=icy+dj, zk=icz+dk;
                if(xi>=0&&xi<sx&&yj>=0&&yj<sy&&zk>=0&&zk<sz)
                    if(vox[xi][yj][zk]!=0 && mat[xi][yj][zk]==MAT_PHBV){
                        mat[xi][yj][zk]=MAT_TPU; placed++;
                    }
            }
        }
        if(placed>0){
            doms[nd]=(TPUDomain){cx,cy,cz,r,placed};
            nd++; current+=placed; cfail=0;
        }
    }
    
    /* Completar con voxeles individuales si falta */
    if(current<target){
        printf("  [V17] RSA: %ld/%ld (%d doms). Completando resto...\n",current,target,nd);
        long navail=total_pol-current;
        for(int i=0;i<sx && current<target;i++)
          for(int j=0;j<sy && current<target;j++)
            for(int k=0;k<sz && current<target;k++)
              if(vox[i][j][k]!=0 && mat[i][j][k]==MAT_PHBV){
                  double p=(double)(target-current)/(double)(navail);
                  if(ran3(seed)<p){mat[i][j][k]=MAT_TPU;current++;}
                  navail--;
              }
    }
    
    /* Estadísticas */
    printf("\n  [V17] === MORFOLOGIA RSA ===\n");
    printf("  Dominios: %d, Intentos: %d\n", nd, att);
    printf("  TPU voxeles: %ld (target %ld, %.1f%%)\n", current, target, 100.0*current/total_pol);
    if(nd>0){
        double rs=0,rn=1e10,rx=0; int vs=0;
        for(int d=0;d<nd;d++){
            rs+=doms[d].radius; vs+=doms[d].n_voxels;
            if(doms[d].radius<rn)rn=doms[d].radius;
            if(doms[d].radius>rx)rx=doms[d].radius;
        }
        double dm=2*rs/nd;
        printf("  Radio: mean=%.2f min=%.2f max=%.2f vox\n", rs/nd, rn, rx);
        printf("  Sv = %.3f vox^-1\n", 6.0*((double)current/total_pol)/dm);
    }
    free(doms);
    return nd;
}

/* Verificar percolación PHBV (BFS z=0 → z=sz-1) */
void verificar_percolacion(int ***vox, int ***mat, int sx, int sy, int sz) {
    int ***vis=(int***)malloc(sx*sizeof(int**));
    for(int i=0;i<sx;i++){vis[i]=(int**)malloc(sy*sizeof(int*));
        for(int j=0;j<sy;j++) vis[i][j]=(int*)calloc(sz,sizeof(int));}
    typedef struct{int x,y,z;}C; int qs=sx*sy*sz;
    C *q=(C*)malloc(qs*sizeof(C)); int fr=0,bk=0;
    for(int i=0;i<sx;i++) for(int j=0;j<sy;j++)
        if(vox[i][j][0]!=0&&mat[i][j][0]==MAT_PHBV){vis[i][j][0]=1;q[bk++]=(C){i,j,0};}
    int dirs[6][3]={{1,0,0},{-1,0,0},{0,1,0},{0,-1,0},{0,0,1},{0,0,-1}};
    int top=0; long conn=0;
    while(fr<bk){C c=q[fr++];conn++;if(c.z==sz-1)top=1;
        for(int d=0;d<6;d++){int nx=c.x+dirs[d][0],ny=c.y+dirs[d][1],nz=c.z+dirs[d][2];
            if(nx>=0&&nx<sx&&ny>=0&&ny<sy&&nz>=0&&nz<sz)
                if(!vis[nx][ny][nz]&&vox[nx][ny][nz]!=0&&mat[nx][ny][nz]==MAT_PHBV)
                    {vis[nx][ny][nz]=1;q[bk++]=(C){nx,ny,nz};}}}
    long pt=0;
    for(int i=0;i<sx;i++) for(int j=0;j<sy;j++) for(int k=0;k<sz;k++)
        if(vox[i][j][k]!=0&&mat[i][j][k]==MAT_PHBV) pt++;
    printf("  [V17] Percolacion PHBV: %s, conectado: %ld/%ld (%.1f%%)\n",
           top?"SI":"NO",conn,pt,100.0*conn/(pt>0?pt:1));
    for(int i=0;i<sx;i++){for(int j=0;j<sy;j++)free(vis[i][j]);free(vis[i]);}
    free(vis); free(q);
}

/* Exportar corte de morfología */
void exportar_corte(int ***vox, int ***mat, int sx, int sy, int sz, const char *fn, int zs) {
    FILE *f=fopen(fn,"w"); if(!f)return;
    fprintf(f,"x,y,material\n");
    for(int i=0;i<sx;i++) for(int j=0;j<sy;j++)
        if(vox[i][j][zs]!=0) fprintf(f,"%d,%d,%d\n",i,j,mat[i][j][zs]);
    fclose(f); printf("  [V17] Corte z=%d: %s\n",zs,fn);
}

/* =========== CINÉTICA MONOD (idéntica a V14/V16) =========== */

double actualizar_voxel_monod(int i, int j, int k,
    int ***vox, int ***mat, double ***sub, double ***bio, double temp, double pcf) {
    int material=mat[i][j][k];
    double mu_max,ks,y;
    if(material==MAT_PHBV){mu_max=RT_MU_MAX_PHBV;ks=RT_KS_PHBV;y=YIELD_PHBV;}
    else{mu_max=RT_MU_MAX_TPU;ks=KS_TPU;y=YIELD_TPU;}
    double S=sub[i][j][k], X=bio[i][j][k];
    if(S<=0.0001 && material==MAT_PHBV) return 0.0;
    double f_T=calcular_factor_temperatura(temp);
    double mu=mu_max*(S/(ks+S))*f_T;
    double bn=X/RT_CAPACIDAD_CARGA;
    double fc=1.0/(1.0+exp(PENDIENTE_CARGA*(bn-PUNTO_MEDIO_CARGA)));
    if(fc<0)fc=0; if(fc>1)fc=1;
    double dX=(mu-MUERTE_BASAL)*X*fc*DELTA_T_DIAS;
    bio[i][j][k]+=dX;
    if(bio[i][j][k]>RT_CAPACIDAD_CARGA) bio[i][j][k]=RT_CAPACIDAD_CARGA;
    if(bio[i][j][k]<0) bio[i][j][k]=0;
    double dS=(mu*X/y)*DELTA_T_DIAS; if(dS>S)dS=S;
    sub[i][j][k]-=dS; if(sub[i][j][k]<0)sub[i][j][k]=0;
    
    double prob=0;
    if(material==MAT_PHBV){
        prob=dS*RT_MC_AMP*fc;
        double ue=0.000001;
        double fbu=1.0/(1.0+exp(-100.0*(X-ue)));
        if(fbu>0.01){
            double ft=1.0/(1.0+exp(-LAG_TRANSITION_STEEP_DEF*(DIAS_TRANSCURRIDOS-15.0)));
            if(ft<0)ft=0; if(ft>1)ft=1;
            double fb=(X-ue)/(RT_CAPACIDAD_CARGA-ue); if(fb>1)fb=1; if(fb<0)fb=0;
            double pb=(0.001+0.004*fb)*ft*fbu;
            if(S<UMBRAL_SUSTRATO_BASAL) pb*=3.0;
            prob+=pb;
        }
    } else {
        /* V18fix: aplicar lag al TPU usando RT_LAG_TIME_TPU */
        double ft_tpu = 1.0/(1.0+exp(-RT_LAG_STEEP_TPU*(DIAS_TRANSCURRIDOS-RT_LAG_TIME_TPU)));
        if(ft_tpu<0) ft_tpu=0; if(ft_tpu>1) ft_tpu=1;
        prob = RT_PROB_DEGRAD_TPU * ft_tpu;
    }
    if(S<RT_S_COLLAPSE_THR && X>RT_S_COLLAPSE_MIN_BIO){
        double sr=S/RT_S_COLLAPSE_THR;
        double cf=(1.0-sr)*(1.0-sr);
        double bf=X/RT_CAPACIDAD_CARGA; if(bf>1)bf=1;
        double mc_rate=(RT_MONOD_COLLAPSE_RATE>=0)?RT_MONOD_COLLAPSE_RATE:RT_S_COLLAPSE_RATE;
        double rate=(material==MAT_PHBV)?mc_rate:RT_TPU_COLLAPSE_RATE;
        /* V17g: NO retardation here - only in main loop */
        prob+=rate*cf*bf;
    }
    if(prob>1)prob=1; if(prob<0)prob=0;
    return prob;
}

/* =========== BIOMASA Y ELIMINACIÓN =========== */

void redistribuir_biomasa(int x, int y, int z, int ***vox, int ***mat,
    double ***bio, int sx, int sy, int sz, double cap) {
    double b=bio[x][y][z]; if(b<0.001)return;
    int dx[6]={1,-1,0,0,0,0}, dy[6]={0,0,1,-1,0,0}, dz[6]={0,0,0,0,1,-1};
    double pw[6]={0}, pt=0;
    for(int d=0;d<6;d++){
        int nx=x+dx[d],ny=y+dy[d],nz=z+dz[d];
        if(nx>=0&&nx<sx&&ny>=0&&ny<sy&&nz>=0&&nz<sz)
            if(vox[nx][ny][nz]!=0){pw[d]=(mat[nx][ny][nz]==MAT_PHBV)?1.0:RT_TPU_INHERIT;pt+=pw[d];}
    }
    if(pt<0.01)return;
    double bd=b*0.8;
    for(int d=0;d<6;d++) if(pw[d]>0){
        int nx=x+dx[d],ny=y+dy[d],nz=z+dz[d];
        bio[nx][ny][nz]+=bd*pw[d]/pt;
        if(bio[nx][ny][nz]>cap)bio[nx][ny][nz]=cap;
    }
}

void eliminar_voxel(int x, int y, int z, int ***vox, int ***st, int ***mat,
    double ***moi, double ***bio, double ***sub, int sx, int sy, int sz, double cap) {
    redistribuir_biomasa(x,y,z,vox,mat,bio,sx,sy,sz,cap);
    vox[x][y][z]=0; st[x][y][z]=0; moi[x][y][z]=1.0; bio[x][y][z]=0; sub[x][y][z]=0;
}

/* =========== MAIN =========== */

int main(int argc, char *argv[]) {
    printf("\n================================================================\n");
    printf("  SIMULACION V17g - COLLAPSE RATE RETARDATION (MAIN LOOP)\n");
    printf("  Cinetica: V14 Monod+CTMI+Jacobi (calibrada)\n");
    printf("  Morfologia: RSA log-normal (Martinez-Abad 2016)\n");
    printf("================================================================\n\n");
    
    int amb=2; double hr=50;
    
    /* Parse args - primera pasada: ambiente */
    for(int a=1;a<argc;a++){
        if(!strcmp(argv[a],"-compost"))amb=2;
        else if(!strcmp(argv[a],"-aire")||!strcmp(argv[a],"--air")){amb=1;if(a+1<argc&&argv[a+1][0]!='-'){hr=atof(argv[++a]);}}
        else if(!strcmp(argv[a],"-agua")||!strcmp(argv[a],"--water"))amb=0;
    }
    switch(amb){case 0:config_agua(&current_env);break;case 1:config_aire(&current_env,hr);break;default:config_compost(&current_env);}
    
    char csv[256]=""; int SIZE_X=0,SIZE_Y=0,SIZE_Z=0;
    long total_mcs=DEFAULT_MCS; double target_days=40.0; int flag_days=0;
    
    /* Parse args - segunda pasada: todo lo demás */
    for(int a=1;a<argc;a++){
        if(!strcmp(argv[a],"-csv")&&a+1<argc){strcpy(csv,argv[++a]);}
        else if(!strcmp(argv[a],"-mcs")&&a+1<argc){total_mcs=atol(argv[++a]);}
        else if(!strcmp(argv[a],"-days")&&a+1<argc){flag_days=1;target_days=atof(argv[++a]);total_mcs=(long)(target_days/DELTA_T_DIAS);}
        else if(!strcmp(argv[a],"-seed")&&a+1<argc){RT_SEED=atol(argv[++a]);RT_SEED_PROVIDED=1;}
        else if(!strcmp(argv[a],"-phbv")&&a+1<argc){RT_PHBV_FRACTION=atof(argv[++a]);if(RT_PHBV_FRACTION<0)RT_PHBV_FRACTION=0;if(RT_PHBV_FRACTION>1)RT_PHBV_FRACTION=1;}
        else if(!strcmp(argv[a],"-mu_phbv")&&a+1<argc)RT_MU_MAX_PHBV=atof(argv[++a]);
        else if(!strcmp(argv[a],"-ks_phbv")&&a+1<argc)RT_KS_PHBV=atof(argv[++a]);
        else if(!strcmp(argv[a],"-K")&&a+1<argc)RT_CAPACIDAD_CARGA=atof(argv[++a]);
        else if(!strcmp(argv[a],"-exp_morf")&&a+1<argc)RT_EXP_MORF=atof(argv[++a]);
        else if(!strcmp(argv[a],"-lag_steepness")&&a+1<argc)RT_LAG_STEEPNESS=atof(argv[++a]);
        else if(!strcmp(argv[a],"-mu_tpu")&&a+1<argc)RT_MU_MAX_TPU=atof(argv[++a]);
        else if(!strcmp(argv[a],"-prob_tpu")&&a+1<argc)RT_PROB_DEGRAD_TPU=atof(argv[++a]);
        else if(!strcmp(argv[a],"-mc_amp")&&a+1<argc)RT_MC_AMP=atof(argv[++a]);
        else if(!strcmp(argv[a],"-biom_ini")&&a+1<argc)RT_BIOMASA_INICIAL=atof(argv[++a]);
        else if(!strcmp(argv[a],"-lag_phbv")&&a+1<argc)RT_LAG_TIME_PHBV_PURO=atof(argv[++a]);
        else if(!strcmp(argv[a],"-lag_phbv_min")&&a+1<argc)RT_LAG_TIME_PHBV_MIN=atof(argv[++a]);
        else if(!strcmp(argv[a],"-lag_tpu")&&a+1<argc)RT_LAG_TIME_TPU=atof(argv[++a]);
        else if(!strcmp(argv[a],"-lag_steep_tpu")&&a+1<argc)RT_LAG_STEEP_TPU=atof(argv[++a]);
        else if(!strcmp(argv[a],"-lag_transition")&&a+1<argc)RT_LAG_TRANSITION_STEEP=atof(argv[++a]);
        else if(!strcmp(argv[a],"-s_collapse_thr")&&a+1<argc)RT_S_COLLAPSE_THR=atof(argv[++a]);
        else if(!strcmp(argv[a],"-s_collapse_rate")&&a+1<argc)RT_S_COLLAPSE_RATE=atof(argv[++a]);
        else if(!strcmp(argv[a],"-s_collapse_bio")&&a+1<argc)RT_S_COLLAPSE_MIN_BIO=atof(argv[++a]);
        else if(!strcmp(argv[a],"-tpu_inherit")&&a+1<argc)RT_TPU_INHERIT=atof(argv[++a]);
        else if(!strcmp(argv[a],"-diff_cross")&&a+1<argc)RT_DIFF_CROSS=atof(argv[++a]);
        else if(!strcmp(argv[a],"-cometab")&&a+1<argc)RT_COMETAB=atof(argv[++a]);
        else if(!strcmp(argv[a],"-tpu_collapse_rate")&&a+1<argc)RT_TPU_COLLAPSE_RATE=atof(argv[++a]);
        else if(!strcmp(argv[a],"-tpu_decrement")&&a+1<argc)RT_STATE_DEC_TPU=atoi(argv[++a]);
        else if(!strcmp(argv[a],"-codeg_rate")&&a+1<argc)RT_TPU_CODEG_RATE=atof(argv[++a]);
        else if(!strcmp(argv[a],"-enzyme_decay")&&a+1<argc)RT_ENZYME_DECAY=atof(argv[++a]);
        else if(!strcmp(argv[a],"-monod_collapse")&&a+1<argc)RT_MONOD_COLLAPSE_RATE=atof(argv[++a]);
        else if(!strcmp(argv[a],"-collapse_accel")&&a+1<argc)RT_COLLAPSE_ACCEL=atof(argv[++a]);
        else if(!strcmp(argv[a],"-accel_exp")&&a+1<argc)RT_COLLAPSE_ACCEL_EXP=atof(argv[++a]);
        else if(!strcmp(argv[a],"-accel_thr")&&a+1<argc)RT_COLLAPSE_ACCEL_THR=atof(argv[++a]);
        else if(!strcmp(argv[a],"-lowtpu_accel_thr")&&a+1<argc)RT_LOWTPU_ACCEL_THR=atof(argv[++a]);
        else if(!strcmp(argv[a],"-lowtpu_max")&&a+1<argc)RT_LOWTPU_MAX=atof(argv[++a]);
        else if(!strcmp(argv[a],"-accel_thr_hi")&&a+1<argc)RT_ACCEL_THR_HI=atof(argv[++a]);
        else if(!strcmp(argv[a],"-accel_thr_slope")&&a+1<argc)RT_ACCEL_THR_SLOPE=atof(argv[++a]);
        else if(!strcmp(argv[a],"-pure_accel_scale")&&a+1<argc)RT_PURE_ACCEL_SCALE=atof(argv[++a]);
        else if(!strcmp(argv[a],"-pure_collapse_scale")&&a+1<argc)RT_PURE_COLLAPSE_SCALE=atof(argv[++a]);
        else if(!strcmp(argv[a],"-rsa_rmean")&&a+1<argc)RT_RSA_RMEAN=atof(argv[++a]);
        else if(!strcmp(argv[a],"-rsa_sigma")&&a+1<argc)RT_RSA_SIGMA=atof(argv[++a]);
        else if(!strcmp(argv[a],"-cocontinuous"))RT_RSA_COCONT=1;
        else if(!strcmp(argv[a],"-export_morph"))RT_EXPORT_MORPH=1;
        else if(!strcmp(argv[a],"-surf_retard")&&a+1<argc)RT_SURF_RETARD=atof(argv[++a]);
        else if(!strcmp(argv[a],"-surf_exp")&&a+1<argc)RT_SURF_EXP=atof(argv[++a]);
        else if(!strcmp(argv[a],"-surf_thr")&&a+1<argc)RT_SURF_THR=atof(argv[++a]);
        else if(!strcmp(argv[a],"-surf_release_pcf")&&a+1<argc)RT_SURF_RELEASE_PCF=atof(argv[++a]);
        else if(!strcmp(argv[a],"-surf_release_scale")&&a+1<argc)RT_SURF_RELEASE_SCALE=atof(argv[++a]);
        else if(!strcmp(argv[a],"-surf_release_tpu_min")&&a+1<argc)RT_SURF_RELEASE_TPU_MIN=atof(argv[++a]);
        else if(!strcmp(argv[a],"-codeg_thr")&&a+1<argc)RT_CODEG_THR=atof(argv[++a]);
        else if(!strcmp(argv[a],"-tpu_pcf_floor")&&a+1<argc)RT_TPU_PCF_FLOOR=atof(argv[++a]);
        else if(!strcmp(argv[a],"-tpu_late_boost")&&a+1<argc)RT_TPU_LATE_BOOST=atof(argv[++a]);
        else if(!strcmp(argv[a],"-surface_only")&&a+1<argc)current_env.surface_only=atoi(argv[++a]);
        else if(!strcmp(argv[a],"-codeg_pow")&&a+1<argc)RT_CODEG_POW=atof(argv[++a]);
        else if(!strcmp(argv[a],"-codeg_rc")&&a+1<argc)RT_CODEG_RC=atof(argv[++a]);
        else if(!strcmp(argv[a],"-frag_rate")&&a+1<argc)RT_FRAG_RATE=atof(argv[++a]);
        else if(!strcmp(argv[a],"-frag_thr")&&a+1<argc)RT_FRAG_THR=atof(argv[++a]);
        else if(!strcmp(argv[a],"-codeg_gate")&&a+1<argc)RT_CODEG_GATE=atof(argv[++a]);
        else if(!strcmp(argv[a],"-late_onset")&&a+1<argc)RT_LATE_ONSET=atof(argv[++a]);
        else if(!strcmp(argv[a],"-codeg_thr_lo")&&a+1<argc)RT_CODEG_THR_LO=atof(argv[++a]);
        else if(!strcmp(argv[a],"-perc_sat")&&a+1<argc)RT_PERC_SAT=atof(argv[++a]);
        else if(!strcmp(argv[a],"-partial_late_scale")&&a+1<argc)RT_PARTIAL_LATE_SCALE=atof(argv[++a]);
        else if(!strcmp(argv[a],"-partial_cometab_scale")&&a+1<argc)RT_PARTIAL_COMETAB_SCALE=atof(argv[++a]);
        else if(!strcmp(argv[a],"-partial_codeg_scale")&&a+1<argc)RT_PARTIAL_CODEG_SCALE=atof(argv[++a]);
        else if(!strcmp(argv[a],"-trap_collapse_scale")&&a+1<argc)RT_TRAP_COLLAPSE_SCALE=atof(argv[++a]);
        else if(!strcmp(argv[a],"-partial_codeg_hicut")&&a+1<argc)RT_PARTIAL_CODEG_HICUT=atof(argv[++a]);
        else if(!strcmp(argv[a],"-temp")&&a+1<argc){current_env.temperature=atof(argv[++a]);}
    }
    
    if(!strlen(csv)){
        printf("ERROR: -csv requerido\n");
        printf("Uso: %s -csv arch.csv -days 41 -compost -phbv 0.7 -seed 101\n",argv[0]);
        printf("V17: -rsa_rmean <r> -rsa_sigma <s> -cocontinuous -export_morph\n");
        printf("V17g: -surf_retard <k> -surf_exp <n> -surf_thr <t>\n");
        return 1;
    }
    
    double total_days=total_mcs*DELTA_T_DIAS;
    printf("Ambiente: %s  T=%.1fC  (CTMI=%.4f)\n",current_env.name,current_env.temperature,calcular_factor_temperatura(current_env.temperature));
    printf("CSV: %s, MCS: %ld, Dias: %.1f\n\n",csv,total_mcs,total_days);
    if(RT_SURF_RETARD>0)
        printf("V17g: surf_retard=%.2f, surf_exp=%.2f, surf_thr=%.2f\n\n",
               RT_SURF_RETARD,RT_SURF_EXP,RT_SURF_THR);
    
    /* Leer CSV */
    FILE *fin=fopen(csv,"r");
    if(!fin){printf("ERROR: no se puede abrir %s\n",csv);return 1;}
    int nl=0; char lb[1024]; while(fgets(lb,sizeof(lb),fin))nl++; rewind(fin);
    VoxelData *data=(VoxelData*)malloc(nl*sizeof(VoxelData));
    int cnt=0,mx=0,my=0,mz=0;
    while(fgets(lb,sizeof(lb),fin)&&cnt<nl){
        int x,y,z; double v;
        if(sscanf(lb,"%d,%d,%d,%lf",&x,&y,&z,&v)==4||sscanf(lb,"%d\t%d\t%d\t%lf",&x,&y,&z,&v)==4){
            data[cnt]=(VoxelData){x,y,z,v};
            if(x>mx)mx=x; if(y>my)my=y; if(z>mz)mz=z; cnt++;
        }
    }
    fclose(fin);
    SIZE_X=mx+1; SIZE_Y=my+1; SIZE_Z=mz+1;
    printf("Voxeles: %d, Dim: %dx%dx%d\n",cnt,SIZE_X,SIZE_Y,SIZE_Z);
    
    /* Allocate 3D arrays */
    #define ALLOC3D_INT(a) a=(int***)malloc(SIZE_X*sizeof(int**)); \
        for(int i=0;i<SIZE_X;i++){a[i]=(int**)malloc(SIZE_Y*sizeof(int*)); \
        for(int j=0;j<SIZE_Y;j++) a[i][j]=(int*)calloc(SIZE_Z,sizeof(int));}
    #define ALLOC3D_DBL(a) a=(double***)malloc(SIZE_X*sizeof(double**)); \
        for(int i=0;i<SIZE_X;i++){a[i]=(double**)malloc(SIZE_Y*sizeof(double*)); \
        for(int j=0;j<SIZE_Y;j++) a[i][j]=(double*)calloc(SIZE_Z,sizeof(double));}
    
    int ***voxel,***voxel_state,***voxel_material;
    double ***voxel_moisture,***voxel_biomass,***voxel_substrate;
    double ***jac_biomass,***jac_moisture;
    ALLOC3D_INT(voxel); ALLOC3D_INT(voxel_state); ALLOC3D_INT(voxel_material);
    ALLOC3D_DBL(voxel_moisture); ALLOC3D_DBL(voxel_biomass); ALLOC3D_DBL(voxel_substrate);
    ALLOC3D_DBL(jac_biomass); ALLOC3D_DBL(jac_moisture);
    
    /* Seed */
    if(RT_SEED_PROVIDED) idum=-RT_SEED; else idum=-(long)time(NULL);
    srand(RT_SEED_PROVIDED?(unsigned)RT_SEED:(unsigned)time(NULL));
    
    /* Cargar geometría */
    long vpol=0;
    for(int n=0;n<cnt;n++){
        int x=data[n].x,y=data[n].y,z=data[n].z;
        if(data[n].valor>0.5){voxel[x][y][z]=1;voxel_state[x][y][z]=255;voxel_substrate[x][y][z]=1.0;vpol++;}
    }
    free(data);
    printf("Voxeles polimero: %ld\n\n",vpol);
    
    /* === V17: Generar morfología === */
    printf("=== V17: MORFOLOGIA ===\n");
    int ndom=generar_sea_island_RSA(voxel_material,voxel,SIZE_X,SIZE_Y,SIZE_Z,RT_PHBV_FRACTION,&idum);
    if(RT_PHBV_FRACTION>0.01 && RT_PHBV_FRACTION<0.99)
        verificar_percolacion(voxel,voxel_material,SIZE_X,SIZE_Y,SIZE_Z);
    
    long vp=0,vt=0;
    for(int i=0;i<SIZE_X;i++) for(int j=0;j<SIZE_Y;j++) for(int k=0;k<SIZE_Z;k++)
        if(voxel[i][j][k]!=0){if(voxel_material[i][j][k]==MAT_PHBV)vp++;else vt++;}
    printf("  Final: PHBV=%ld (%.1f%%) TPU=%ld (%.1f%%)\n\n",vp,100.0*vp/vpol,vt,100.0*vt/vpol);
    
    if(RT_EXPORT_MORPH){
        char mf[256]; sprintf(mf,"morfologia_z%d_PBH%d_TPU%d.csv",SIZE_Z/2,
            (int)(RT_PHBV_FRACTION*100),(int)((1-RT_PHBV_FRACTION)*100));
        exportar_corte(voxel,voxel_material,SIZE_X,SIZE_Y,SIZE_Z,mf,SIZE_Z/2);
    }
    
    /* Inoculación isotrópica */
    long vi=0;
    for(int i=0;i<SIZE_X;i++) for(int j=0;j<SIZE_Y;j++) for(int k=0;k<SIZE_Z;k++)
        if(voxel[i][j][k]!=0){
            if(i==0||i==mx||j==0||j==my||k==0||k==mz)
                {voxel_moisture[i][j][k]=0.9;voxel_biomass[i][j][k]=RT_BIOMASA_INICIAL;vi++;}
        }
    printf("Inoculados: %ld\n",vi);
    
    /* Archivo salida */
    char fn2[300]; char an[50];
    int pp=(int)(RT_PHBV_FRACTION*100),tp=(int)((1-RT_PHBV_FRACTION)*100),tc=(int)current_env.temperature;
    switch(current_env.type){case ENV_WATER:strcpy(an,"Agua");break;case ENV_AIR:strcpy(an,"Aire");break;default:strcpy(an,"Compost");}
    sprintf(fn2,"%s_V17_PBH%d-TPU%d_%dC_%ddias.txt",an,pp,tp,tc,(int)target_days);
    FILE *fout=fopen(fn2,"w");
    if(fout){
        fprintf(fout,"# V17g RSA Sea-Island | %s | PHBV/TPU %d/%d | %d dominios",current_env.name,pp,tp,ndom);
        if(RT_SURF_RETARD>0) fprintf(fout," | retard=%.2f exp=%.2f thr=%.2f",RT_SURF_RETARD,RT_SURF_EXP,RT_SURF_THR);
        fprintf(fout,"\n");
        fprintf(fout,"# MCS\tDias\tVoxels\tPHBV\tTPU\tDegr(%%)\tRest(%%)\tBio_mean\n");
        fclose(fout);
    }
    
    /* BMP */
    int BD_X=SIZE_X*VOXEL_SCALE*2, BD_Y=SIZE_Y*VOXEL_SCALE*2;
    unsigned char **BR=(unsigned char**)malloc(BD_X*sizeof(unsigned char*));
    unsigned char **BG=(unsigned char**)malloc(BD_X*sizeof(unsigned char*));
    unsigned char **BB=(unsigned char**)malloc(BD_X*sizeof(unsigned char*));
    for(int i=0;i<BD_X;i++){BR[i]=(unsigned char*)malloc(BD_Y);BG[i]=(unsigned char*)malloc(BD_Y);BB[i]=(unsigned char*)malloc(BD_Y);}
    
    double tpi=(double)vpol;

    /* SNAPSHOT CONFIG */
    int snap_days[] = {0, 6, 13, 20, 28, 34,36, 41};
    int n_snaps = 8;
    int snap_done[8] = {0,0,0,0,0,0,0,0};
    {
        char sf[256]; sprintf(sf, "snap_day%02d.bin", 0);
        FILE *fs = fopen(sf, "wb");
        if(fs){
            int dims[3] = {SIZE_X, SIZE_Y, SIZE_Z};
            fwrite(dims, sizeof(int), 3, fs);
            for(int i=0;i<SIZE_X;i++) for(int j=0;j<SIZE_Y;j++) for(int k=0;k<SIZE_Z;k++){
                unsigned char v = (voxel[i][j][k] > 0) ? 1 : 0;
                unsigned char m = (unsigned char)voxel_material[i][j][k];
                unsigned char s = (unsigned char)voxel_state[i][j][k];
                fwrite(&v, 1, 1, fs); fwrite(&m, 1, 1, fs); fwrite(&s, 1, 1, fs);
            }
            fclose(fs); printf("SNAP: day 0 saved\n");
        }
        snap_done[0] = 1;
    }

    
    /* ===== BUCLE MC ===== */
    printf("\n================================================================\n");
    printf("  MONTE CARLO V17g - %ld MCS (%.1f dias)\n",total_mcs,total_days);
    printf("================================================================\n\n");
    
    clock_t t0=clock();
    static long prev_phbv=-1; static double enzyme_level=0;
    long mcs;
    
    for(mcs=1;mcs<=total_mcs;mcs++){
        DIAS_TRANSCURRIDOS=mcs*DELTA_T_DIAS;
        double cd=mcs_to_days(mcs), ta=current_env.temperature;
        double pcf=0;
        if(vp>0&&prev_phbv>=0){
            pcf=1.0-(double)prev_phbv/(double)vp;
            if(pcf<0)pcf=0; if(pcf>1)pcf=1;
            if((double)prev_phbv/(double)vp>0.01) enzyme_level=pcf;
            else enzyme_level*=RT_ENZYME_DECAY;
        } else if(vp>0&&prev_phbv==0){pcf=1;enzyme_level*=RT_ENZYME_DECAY;}
        
        long pa=0,ta2=0; double bt=0; long va=0;
        
        for(int i=0;i<SIZE_X;i++) for(int j=0;j<SIZE_Y;j++) for(int k=0;k<SIZE_Z;k++){
            if(voxel[i][j][k]==0) continue;
            if(current_env.surface_only && !es_superficie(voxel,i,j,k,SIZE_X,SIZE_Y,SIZE_Z)) continue;
            
            double pd=actualizar_voxel_monod(i,j,k,voxel,voxel_material,voxel_substrate,voxel_biomass,ta,pcf);
            int mn=voxel_material[i][j][k];
            
            /* Factor morfológico TPU */
            if(mn==MAT_TPU && RT_PHBV_FRACTION>0.01){
                int vacc=0;
                int d3x[6]={1,-1,0,0,0,0},d3y[6]={0,0,1,-1,0,0},d3z[6]={0,0,0,0,1,-1};
                for(int d=0;d<6;d++){
                    int nx=i+d3x[d],ny=j+d3y[d],nz=k+d3z[d];
                    if(nx>=0&&nx<SIZE_X&&ny>=0&&ny<SIZE_Y&&nz>=0&&nz<SIZE_Z){
                        if(voxel[nx][ny][nz]==0||voxel_material[nx][ny][nz]==MAT_PHBV) vacc++;
                    } else vacc++;
                }
                pd*=pow((double)vacc/6.0,RT_EXP_MORF);
                if(pd<0.00001)pd=0.00001;
            }
            
            /* Liberación local del TPU por erosión de la matriz PHBV vecina (Martínez-Abad:
               el TPU disperso se pierde como fragmentos al erosionarse el PHBV que lo rodea).
               Gateado por percolación: solo si el PHBV es la fase continua (PHBV>RT_CODEG_THR).
               Para 0/100 no hay vecinos PHBV (ne=0) y para 50/50 el gate lo apaga => meseta. */
            /* perc: gate de percolación SUAVE. Rampa 0..1 en [THR_LO, THR]. Con THR_LO==THR
               recupera el gate duro V19. Con THR_LO<THR, el 50/50 recibe co-metabolismo PARCIAL
               (fase co-continua: parte del TPU es alcanzable por el frente, parte queda atrapada). */
            double perc;
            if(RT_CODEG_THR_LO>=RT_CODEG_THR) perc=(RT_PHBV_FRACTION>RT_CODEG_THR)?1.0:0.0;
            else { perc=(RT_PHBV_FRACTION-RT_CODEG_THR_LO)/(RT_CODEG_THR-RT_CODEG_THR_LO);
                   if(perc<0)perc=0; if(perc>1)perc=1; }
            /* Atrapamiento por percolación: una fracción (reach_frac) de los vóxeles de TPU es
               alcanzable por los mecanismos de co-degradación; el resto queda atrapado en la fase
               co-continua (nunca co-degrada, solo hidrólisis base). Hash determinista por vóxel
               => reproducible. reach_frac = perc*perc_sat: 60/40 -> ~1 (todo alcanzable);
               50/50 -> parcial => meseta incompleta ~68%; 0/100 -> 0 (sin PHBV) pero conserva
               su hidrólisis base (no gateada). */
            /* perc_sat SOLO cae en régimen parcial (perc<1). Los blends (perc>=1) conservan todo
               el TPU alcanzable => completan al 100% como en V19. El cap de saturación modela el
               atrapamiento co-continuo específico de la composición cerca del umbral (50/50). */
            double reach_frac = (perc>=1.0) ? 1.0 : perc*RT_PERC_SAT;
            unsigned int hh = (unsigned int)(i*73856093u ^ j*19349663u ^ k*83492791u);
            double hu = (hh & 0xFFFFFF)/(double)0x1000000;  /* uniforme [0,1) estable */
            int reachable = (hu < reach_frac);
            if(mn==MAT_TPU && reachable){
                int ne=0;
                int d3x[6]={1,-1,0,0,0,0},d3y[6]={0,0,1,-1,0,0},d3z[6]={0,0,0,0,1,-1};
                for(int d=0;d<6;d++){
                    int nx=i+d3x[d],ny=j+d3y[d],nz=k+d3z[d];
                    if(nx>=0&&nx<SIZE_X&&ny>=0&&ny<SIZE_Y&&nz>=0&&nz<SIZE_Z)
                        if(voxel[nx][ny][nz]==0&&voxel_material[nx][ny][nz]==MAT_PHBV) ne++;
                }
                if(ne>0){
                    double cm = RT_COMETAB;
                    if(perc>0.0 && perc<1.0) cm *= RT_PARTIAL_COMETAB_SCALE; /* reforzar en 50/50 */
                    pd += cm*((double)ne/6.0);
                }
            }
            
            /* V18fix: Late TPU boost cuando PHBV casi agotado (pcf>=0.90)
               Modela degradación acelerada del TPU expuesto tras consumo PHBV */
            if(mn==MAT_TPU && reachable && RT_TPU_LATE_BOOST>0 && RT_PHBV_FRACTION>0.01 && pcf>=RT_LATE_ONSET){
                double ramp = (pcf - RT_LATE_ONSET) / (1.0 - RT_LATE_ONSET);
                if(ramp>1.0) ramp=1.0;
                double lb = RT_TPU_LATE_BOOST;
                if(perc>0.0 && perc<1.0) lb *= RT_PARTIAL_LATE_SCALE; /* apagar/reducir en 50/50 */
                pd += lb * ramp;
            }
            
            /* Fragmentación mecánica (Martínez-Abad Fig.7: trozos <2mm hacia d28 -> compleción
               rápida por exposición de superficie nueva). Gateada por degradación total y por
               percolación: solo si el PHBV es la fase continua (PHBV>RT_CODEG_THR). El 50/50 no
               fragmenta (queda por debajo del gate) -> meseta; el 0/100 nunca alcanza FRAG_THR. */
            if(RT_FRAG_RATE>0 && RT_PHBV_FRACTION>RT_CODEG_THR){
                if(pcf>RT_FRAG_THR){
                    double fn=(pcf-RT_FRAG_THR)/(1.0-RT_FRAG_THR);
                    pd+=RT_FRAG_RATE*fn;
                }
            }
            
            /* Co-degradación enzimática global TPU (con gate duro de frente: cero hasta pcf>gate) */
            if(mn==MAT_TPU && reachable && perc>0 && pcf>RT_CODEG_GATE
               && !(perc<1.0 && pcf>=RT_PARTIAL_CODEG_HICUT)){ /* ventana [gate,hicut] en régimen parcial */
                double tf=1.0-RT_PHBV_FRACTION;
                double rat=RT_PHBV_FRACTION/tf, rc=RT_CODEG_RC;
                double sc=(rat<rc)?rat/rc:1.0;
                double ac=sqrt(tf/0.35); if(ac>1)ac=1;
                double cg=RT_TPU_CODEG_RATE;
                if(perc>0.0 && perc<1.0) cg *= RT_PARTIAL_CODEG_SCALE; /* frenar creep sostenido en 50/50 */
                pd+=cg*pow(enzyme_level,RT_CODEG_POW)*sc*ac;
            }
            
            /* Colapso sustrato agotado - WITH V17g RETARDATION + V18 ACCELERATION */
            int coll=0;
            double Sn=voxel_substrate[i][j][k], Xn=voxel_biomass[i][j][k];
            if(Sn<RT_S_COLLAPSE_THR && Xn>RT_S_COLLAPSE_MIN_BIO){
                double pc2=(RT_S_COLLAPSE_THR-Sn)/RT_S_COLLAPSE_THR;
                pc2*=pc2; pc2*=(Xn/RT_CAPACIDAD_CARGA);
                double frac_deg=(tpi>0)?(tpi-vpol)/tpi:0;
                /* V18fix: floor prevents TPU collapse going to zero when PHBV fully consumed */
                double tpu_pcf_factor = (1.0-pcf) > RT_TPU_PCF_FLOOR ? (1.0-pcf) : RT_TPU_PCF_FLOOR;
                double rate=(mn==MAT_PHBV)?RT_S_COLLAPSE_RATE:RT_TPU_COLLAPSE_RATE*tpu_pcf_factor;
                if(mn==MAT_PHBV && RT_PHBV_FRACTION>=1.0) rate*=RT_PURE_COLLAPSE_SCALE; /* V24: tasa base baja SOLO 100/0 -> arregla su overshoot de d28 */
                /* V20: TPU atrapado (unreachable) en régimen parcial casi no colapsa -> meseta real */
                if(mn==MAT_TPU && !reachable && perc>0.0 && perc<1.0) rate *= RT_TRAP_COLLAPSE_SCALE;
                double acthr=RT_COLLAPSE_ACCEL_THR;
                /* V27: rampa lineal accel_thr(tpu_frac) para blends de regimen pleno (perc>=1, no puro).
                   Bajo TPU -> thr alto (protege d28); alto TPU -> thr bajo (compleccion agresiva). */
                if(RT_PHBV_FRACTION<1.0 && perc>=1.0){
                    double tf=1.0-RT_PHBV_FRACTION;
                    if(RT_ACCEL_THR_HI>=0){
                        double t=RT_ACCEL_THR_HI-RT_ACCEL_THR_SLOPE*tf;
                        if(t<RT_COLLAPSE_ACCEL_THR)t=RT_COLLAPSE_ACCEL_THR;
                        if(t>RT_ACCEL_THR_HI)t=RT_ACCEL_THR_HI;
                        acthr=t;
                    } else if(RT_LOWTPU_ACCEL_THR>=0 && tf<=RT_LOWTPU_MAX){
                        acthr=RT_LOWTPU_ACCEL_THR; /* V26 fallback */
                    }
                }
                if(RT_COLLAPSE_ACCEL>0 && frac_deg>acthr){
                    double f_norm=(frac_deg-acthr)/(1.0-acthr);
                    double ca=RT_COLLAPSE_ACCEL;
                    if(mn==MAT_PHBV && RT_PHBV_FRACTION>=1.0) ca*=RT_PURE_ACCEL_SCALE; /* V22: solo 100/0 */
                    rate*=(1.0+ca*pow(f_norm,RT_COLLAPSE_ACCEL_EXP));
                }
                /* V17g: retardar collapse rate para PHBV en blends (MAIN LOOP ONLY) */
                if(mn==MAT_PHBV && RT_SURF_RETARD>0 && RT_PHBV_FRACTION<1.0){
                    double tpu_frac=1.0-RT_PHBV_FRACTION;
                    if(tpu_frac <= RT_SURF_THR){
                        double retard_str = RT_SURF_RETARD;
                        if(pcf > RT_SURF_RELEASE_PCF && tpu_frac >= RT_SURF_RELEASE_TPU_MIN) retard_str *= RT_SURF_RELEASE_SCALE; /* V23: libera la cola en fase tardia (solo blends con retard fuerte) */
                        rate *= exp(-retard_str * pow(tpu_frac, RT_SURF_EXP) * (1.0-pcf));
                    }
                }
                pc2*=rate; if(pc2>1)pc2=1;
                if(ran3(&idum)<pc2){
                    eliminar_voxel(i,j,k,voxel,voxel_state,voxel_material,voxel_moisture,voxel_biomass,voxel_substrate,SIZE_X,SIZE_Y,SIZE_Z,RT_CAPACIDAD_CARGA);
                    vpol--; coll=1;
                }
            }
            
            /* Degradación probabilística */
            if(!coll && ran3(&idum)<pd){
                int cs=voxel_state[i][j][k];
                int dec=(mn==MAT_TPU)?RT_STATE_DEC_TPU:STATE_DECREMENT;
                if(cs>dec) voxel_state[i][j][k]-=dec;
                else{
                    eliminar_voxel(i,j,k,voxel,voxel_state,voxel_material,voxel_moisture,voxel_biomass,voxel_substrate,SIZE_X,SIZE_Y,SIZE_Z,RT_CAPACIDAD_CARGA);
                    vpol--; coll=1;
                }
            }
            
            if(!coll&&voxel[i][j][k]!=0){
                if(voxel_material[i][j][k]==MAT_PHBV)pa++;else ta2++;
                bt+=voxel_biomass[i][j][k]; va++;
            }
        }
        
        /* Difusión Jacobi */
        #define PD_H 0.98
        #define PD_B 0.90
        #define TF_D 0.12
        int dirs[6][3]={{1,0,0},{-1,0,0},{0,1,0},{0,-1,0},{0,0,1},{0,0,-1}};
        for(int i=0;i<SIZE_X;i++) for(int j=0;j<SIZE_Y;j++) for(int k=0;k<SIZE_Z;k++){
            jac_moisture[i][j][k]=voxel_moisture[i][j][k];
            jac_biomass[i][j][k]=voxel_biomass[i][j][k];
        }
        for(int i=0;i<SIZE_X;i++) for(int j=0;j<SIZE_Y;j++) for(int k=0;k<SIZE_Z;k++){
            if(jac_moisture[i][j][k]<0.01)continue;
            for(int d=0;d<6;d++){int ni=i+dirs[d][0],nj=j+dirs[d][1],nk=k+dirs[d][2];
                if(ni<0||ni>=SIZE_X||nj<0||nj>=SIZE_Y||nk<0||nk>=SIZE_Z)continue;
                if(jac_moisture[ni][nj][nk]<jac_moisture[i][j][k]&&ran3(&idum)<PD_H){
                    double df=jac_moisture[i][j][k]-jac_moisture[ni][nj][nk];
                    double tr=TF_D*df;
                    voxel_moisture[ni][nj][nk]+=tr; voxel_moisture[i][j][k]-=tr;
                }}
            if(voxel_moisture[i][j][k]<0)voxel_moisture[i][j][k]=0;
        }
        for(int i=0;i<SIZE_X;i++) for(int j=0;j<SIZE_Y;j++) for(int k=0;k<SIZE_Z;k++)
            if(voxel_moisture[i][j][k]>1)voxel_moisture[i][j][k]=1;
        for(int i=0;i<SIZE_X;i++) for(int j=0;j<SIZE_Y;j++) for(int k=0;k<SIZE_Z;k++){
            if(jac_biomass[i][j][k]<0.0001)continue;
            int ms=voxel_material[i][j][k];
            for(int d=0;d<6;d++){int ni=i+dirs[d][0],nj=j+dirs[d][1],nk=k+dirs[d][2];
                if(ni<0||ni>=SIZE_X||nj<0||nj>=SIZE_Y||nk<0||nk>=SIZE_Z)continue;
                if(jac_biomass[ni][nj][nk]<jac_biomass[i][j][k]&&voxel_moisture[ni][nj][nk]>0.2&&ran3(&idum)<PD_B){
                    double af=1.0;
                    if(voxel[ni][nj][nk]!=0){int md=voxel_material[ni][nj][nk];af=(ms==md)?1.0:RT_DIFF_CROSS;}
                    double df=jac_biomass[i][j][k]-jac_biomass[ni][nj][nk];
                    voxel_biomass[ni][nj][nk]+=TF_D*df*af; voxel_biomass[i][j][k]-=TF_D*df*af;
                }}
            if(voxel_biomass[i][j][k]<0)voxel_biomass[i][j][k]=0;
        }
        
        double bm=(va>0)?bt/va:0;
        prev_phbv=pa;
        
        if(mcs%REPORT_FREQUENCY==0||mcs==1||mcs==total_mcs){
            double pct=(tpi-vpol)/tpi*100;
            printf("[%3.0f%%] d%.1f MCS%ld: pol=%ld (%.1f%%) P=%ld T=%ld B=%.6f\n",
                   (double)mcs/total_mcs*100,cd,mcs,vpol,pct,pa,ta2,bm);
            
        for(int si=1; si<n_snaps; si++){
            if(!snap_done[si] && cd >= snap_days[si] - 0.5){
                char sf[256]; sprintf(sf, "snap_day%02d.bin", snap_days[si]);
                FILE *fs = fopen(sf, "wb");
                if(fs){
                    int dims[3] = {SIZE_X, SIZE_Y, SIZE_Z};
                    fwrite(dims, sizeof(int), 3, fs);
                    for(int ii=0;ii<SIZE_X;ii++) for(int jj=0;jj<SIZE_Y;jj++) for(int kk=0;kk<SIZE_Z;kk++){
                        unsigned char v = (voxel[ii][jj][kk] > 0) ? 1 : 0;
                        unsigned char m = (unsigned char)voxel_material[ii][jj][kk];
                        unsigned char s = (unsigned char)voxel_state[ii][jj][kk];
                        fwrite(&v, 1, 1, fs); fwrite(&m, 1, 1, fs); fwrite(&s, 1, 1, fs);
                    }
                    fclose(fs); printf("SNAP: day %d saved (d=%.1f)\n", snap_days[si], cd);
                }
                snap_done[si] = 1;
            }
        }

            fflush(stdout);
            fout=fopen(fn2,"a");
            if(fout){fprintf(fout,"%ld\t%.2f\t%ld\t%ld\t%ld\t%.4f\t%.4f\t%.8f\n",
                mcs,cd,vpol,pa,ta2,(tpi-vpol)/tpi*100,(double)vpol/tpi*100,bm);fclose(fout);}
        }
        if(vpol==0){printf("OK: 100%% degradado dia %.1f\n",cd);break;}
    }
    
    /* Resultados */
    printf("\n=== V17g COMPLETADA ===\n");
    double tt=(double)(clock()-t0)/CLOCKS_PER_SEC;
    double fd=(tpi>0)?(tpi-vpol)/tpi:0;
    printf("Tiempo: %.2fs, Degradado: %.2f%%, Restante: %ld\n",tt,fd*100,vpol);
    fout=fopen(fn2,"a");
    if(fout){fprintf(fout,"\n# V17g: %.2fs, degr=%.2f%%, %d dominios RSA\n",tt,fd*100,ndom);fclose(fout);}
    printf("Resultados: %s\n",fn2);
    
    /* Free */
    #define FREE3D(a,T) for(int i=0;i<SIZE_X;i++){for(int j=0;j<SIZE_Y;j++)free(a[i][j]);free(a[i]);}free(a);
    FREE3D(voxel,int); FREE3D(voxel_state,int); FREE3D(voxel_material,int);
    FREE3D(voxel_moisture,double); FREE3D(voxel_biomass,double); FREE3D(voxel_substrate,double);
    FREE3D(jac_biomass,double); FREE3D(jac_moisture,double);
    for(int i=0;i<BD_X;i++){free(BR[i]);free(BG[i]);free(BB[i]);}
    free(BR);free(BG);free(BB);
    
    printf("V17g FINALIZADA\n");
    return 0;
}

/* ==================================================
   === USO V17g ===
   ==================================================
   gcc -O2 -o degradacion_film17g.exe degradacion_film17g.c -lm
   
   # PHBV puro (100%)
   ./degradacion_film17g.exe -csv voxels.csv -days 41 -compost -phbv 1.0 -seed 101
   
   # Blend 70/30 con retardacion (mejor para 70/30)
   ./degradacion_film17g.exe -csv voxels.csv -days 41 -compost -phbv 0.7 -seed 101 -surf_retard 6 -surf_exp 2 -surf_thr 0.35
   
   # Blend 60/40 (threshold excluye retardacion)
   ./degradacion_film17g.exe -csv voxels.csv -days 41 -compost -phbv 0.6 -seed 101 -surf_retard 6 -surf_exp 2 -surf_thr 0.35
   
   # Sin retardacion (equivale a V17)
   ./degradacion_film17g.exe -csv voxels.csv -days 41 -compost -phbv 0.7 -seed 101
   
================================================== */
