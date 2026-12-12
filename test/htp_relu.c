#include <QnnInterface.h>
#include <dlfcn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static void logmsg(const char *fmt, QnnLog_Level_t level, uint64_t ts,
                   va_list args) {
  vfprintf(stderr, fmt, args);
  fputc('\n', stderr);
}
#define CHECK(op)                                                              \
  do {                                                                         \
    Qnn_ErrorHandle_t code = (op);                                             \
    if (code) {                                                                \
      fprintf(stderr, "%s failed: %llu\n", #op, (unsigned long long)code);     \
      return 1;                                                                \
    }                                                                          \
  } while (0)
int main(void) {
  setbuf(stdout, NULL);
  void *lib = dlopen("libQnnHtp.so", RTLD_NOW);
  if (!lib) {
    puts(dlerror());
    return 1;
  }
  __typeof__(&QnnInterface_getProviders) providers =
      dlsym(lib, "QnnInterface_getProviders");
  const QnnInterface_t **p;
  uint32_t count;
  if (!providers)
    return 1;
  CHECK(providers(&p, &count));
  if (!count || p[0]->apiVersion.coreApiVersion.major != 2)
    return 1;
  printf("HTP backend id=%u API=2.%u\n", p[0]->backendId,
         p[0]->apiVersion.coreApiVersion.minor);
  const QNN_INTERFACE_VER_TYPE *api = &p[0]->QNN_INTERFACE_VER_NAME;
  Qnn_LogHandle_t log;
  Qnn_BackendHandle_t backend;
  Qnn_DeviceHandle_t device;
  Qnn_ContextHandle_t ctx;
  Qnn_GraphHandle_t graph;
  CHECK(api->logCreate(logmsg, QNN_LOG_LEVEL_INFO, &log));
  CHECK(api->backendCreate(log, NULL, &backend));
  CHECK(api->deviceCreate(log, NULL, &device));
  CHECK(api->contextCreate(backend, device, NULL, &ctx));
  CHECK(api->graphCreate(ctx, "relu_probe", NULL, &graph));
  uint32_t dims[] = {1, 1, 1, 128};
  uint8_t in[128], out[128];
  Qnn_Tensor_t t[2] = {QNN_TENSOR_INIT, QNN_TENSOR_INIT};
  for (int i = 0; i < 2; i++) {
    Qnn_TensorV1_t *v = &t[i].v1;
    v->name = i ? "output" : "input";
    v->type = i ? QNN_TENSOR_TYPE_APP_READ : QNN_TENSOR_TYPE_APP_WRITE;
    v->rank = 4;
    v->dimensions = dims;
    v->dataType = QNN_DATATYPE_UFIXED_POINT_8;
    v->quantizeParams.encodingDefinition = QNN_DEFINITION_DEFINED;
    v->quantizeParams.quantizationEncoding =
        QNN_QUANTIZATION_ENCODING_SCALE_OFFSET;
    v->quantizeParams.scaleOffsetEncoding = (Qnn_ScaleOffset_t){0.125f, -128};
    v->memType = QNN_TENSORMEMTYPE_RAW;
    CHECK(api->tensorCreateGraphTensor(graph, &t[i]));
  }
  Qnn_OpConfig_t op = QNN_OPCONFIG_INIT;
  op.v1.name = "activation";
  op.v1.packageName = "qti.aisw";
  op.v1.typeName = "Relu";
  op.v1.numOfInputs = op.v1.numOfOutputs = 1;
  op.v1.inputTensors = t;
  op.v1.outputTensors = t + 1;
  CHECK(api->graphAddNode(graph, op));
  CHECK(api->graphFinalize(graph, NULL, NULL));
  t[0].v1.clientBuf = (Qnn_ClientBuffer_t){in, sizeof(in)};
  t[1].v1.clientBuf = (Qnn_ClientBuffer_t){out, sizeof(out)};
  for (int run = 0; run < 2; run++) {
    for (int i = 0; i < 128; i++)
      in[i] = (37 * i + 73 * run) % 256;
    memset(out, 0, sizeof(out));
    CHECK(api->graphExecute(graph, t, 1, t + 1, 1, NULL, NULL));
    for (int i = 0; i < 128; i++)
      if (out[i] != (in[i] < 128 ? 128 : in[i])) {
        printf("mismatch %d %d %d\n", i, in[i], out[i]);
        return 2;
      }
    printf("pass input %d: 128/128; sample qin=%u qout=%u\n", run, in[3],
           out[3]);
  }
  CHECK(api->contextFree(ctx, NULL));
  CHECK(api->deviceFree(device));
  CHECK(api->backendFree(backend));
  CHECK(api->logFree(log));
  return 0;
}
