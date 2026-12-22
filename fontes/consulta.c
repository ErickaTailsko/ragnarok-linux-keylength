#include <windows.h>
#include <bcrypt.h>
#include <stdio.h>
int main(void) {
    BCRYPT_ALG_HANDLE alg = NULL;
    BCRYPT_KEY_HANDLE key = NULL;
    char dll[MAX_PATH];
    GetModuleFileNameA(GetModuleHandleA("bcrypt.dll"), dll, MAX_PATH);
    printf("DLL: %s\n", dll);
    NTSTATUS status = BCryptOpenAlgorithmProvider(&alg,BCRYPT_RSA_ALGORITHM,NULL,0);
    if (!status) status = BCryptGenerateKeyPair(alg,&key,2048,0);
    if (!status) status = BCryptFinalizeKeyPair(key,0);
    if (!status) {
        DWORD value=0, used=0;
        status=BCryptGetProperty(key,BCRYPT_KEY_LENGTH,(PUCHAR)&value,sizeof(value),&used,0);
        printf("KeyLength: status=%08lx value=%lu bytes=%lu\n",status,value,used);
        if (!status && (value!=2048 || used!=sizeof(value))) status=1;
    } else printf("Provider status=%08lx\n",status);
    if (key) BCryptDestroyKey(key);
    if (alg) BCryptCloseAlgorithmProvider(alg,0);
    return status!=0;
}
