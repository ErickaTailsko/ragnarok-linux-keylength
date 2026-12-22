# Ragnarok Online Americas no Linux: correção de `KeyLength`

Correção comunitária para quem **chega à tela de login** pelo GE-Proton 11-14 e recebe “Não foi possível conectar ao servidor” ao enviar o usuário e a senha. O problema foi observado após a atualização 1652 de 22/12/2026.

O patch acrescenta ao Wine a leitura de `BCRYPT_KEY_LENGTH` em chaves RSA. O cliente pode então consultar o tamanho real da chave em bits pela API do Windows.

**[Baixar o pacote pronto para Linux](https://github.com/ErickaTailsko/ragnarok-linux-keylength/releases/latest)** · [Ver a mudança no Wine](fontes/wine-rsa-keylength.patch) · [Relatar problema](https://github.com/ErickaTailsko/ragnarok-linux-keylength/issues)

## Compatibilidade

- Testado em CachyOS x86-64, Steam nativa, GE-Proton 11-14 e cliente de 32 bits do Ragnarok Online Americas. Na máquina de teste, o jogo já abria antes da correção. O teste bem-sucedido usou XWayland e o perfil Windows 11 do Wine.
- O pacote verifica a versão e as somas SHA-256 da biblioteca original e do componente Unix correspondente. Outras versões do Proton precisam de uma compilação compatível.
- O patch trata a consulta de tamanho da chave. Erros antes do login, falhas do atualizador, problemas do GameGuard e indisponibilidade do servidor estão fora do escopo. A instalação de teste já tinha ajustes locais anteriores de inicialização. O pacote não inclui esses ajustes.
- Não é uma publicação oficial da Gravity, da Valve ou do Wine. Use somente se os termos do serviço permitirem.

## Instalar na Steam

1. Feche o jogo. Anote as opções de inicialização atuais e faça uma cópia de segurança do prefixo se ele contiver dados importantes. Mantenha o **GE-Proton11-14** selecionado em **Propriedades → Compatibilidade**. Se o seu jogo não inicia nessa versão, este procedimento não resolve a inicialização.
2. Em **[Releases](https://github.com/ErickaTailsko/ragnarok-linux-keylength/releases/latest)**, baixe `RO-KeyLength-v1.0.0.tar.gz` e `SHA256SUMS`. Os arquivos automáticos “Source code” não incluem a DLL pronta.
3. No terminal, dentro da pasta dos downloads, confira e extraia:

   ```bash
   sha256sum -c SHA256SUMS
   mkdir -p "$HOME/Games"
   tar -xzf RO-KeyLength-v1.0.0.tar.gz -C "$HOME/Games"
   ```

   Prossiga apenas se a soma estiver correta. O pacote funciona sem `sudo`, com Python 3.9+ e GNU `cp`. Reserve aproximadamente 2 GB para uma cópia privada do Proton se o disco não oferecer cópia por reflink.

4. No atalho de **Ragnarok.exe**, em **Propriedades → Geral → Opções de inicialização**, coloque:

   ```bash
   python3 "$HOME/Games/RO-KeyLength/iniciar.py" %command%
   ```

   Se a configuração atual já funciona até a tela de login e contém variáveis ou outro comando que precisa ser preservado, substitua **apenas** o trecho `%command%` pela linha acima. Deixe um único `%command%`, no final. Não coloque usuário ou senha na linha da Steam.

5. Inicie normalmente. Na primeira abertura, o script cria `~/.local/share/ro-keylength/GE-Proton11-14-v1/`. Ele substitui somente `files/lib/wine/i386-windows/bcrypt.dll` **na cópia** e usa essa cópia para o atalho. O diretório do jogo e o Proton original permanecem no lugar. A Steam pode atualizar o prefixo do jogo como em uma troca de Proton.

Se você já usa outros atalhos com o atualizador renomeado, por exemplo `Ragnarok copia.exe`, configure a linha em cada um. O script mantém o prefixo e o arquivo de destino escolhidos pela Steam para cada atalho. A cópia privada do Proton é compartilhada entre esses atalhos.

O script não registra credenciais, não automatiza logins e desliga o log detalhado do Proton. **Não copie a DLL para a pasta do jogo, para o Windows nem para o Proton compartilhado.**

### Verificar a instalação pelo terminal

Se a Steam fechar o atalho sem mostrar uma mensagem, rode a preparação manual. Ajuste o caminho para a pasta do GE-Proton 11-14 no seu computador:

```bash
python3 "$HOME/Games/RO-KeyLength/iniciar.py" --preparar \
  "$HOME/.local/share/Steam/compatibilitytools.d/GE-Proton11-14"
```

O comando imprime o caminho da cópia preparada ou informa por que parou. Se a versão ou a soma for incompatível, não ignore a verificação. Se a Steam estiver em Flatpak, os caminhos e permissões podem ser diferentes. Essa configuração ainda não foi validada.

### Desfazer

Feche o jogo, restaure as opções de inicialização anteriores e abra uma vez com o Proton anterior. Depois, se nenhum outro atalho usar a cópia, remova pelo gerenciador de arquivos apenas a subpasta correspondente em `~/.local/share/ro-keylength/`. Preserve `steamapps/compatdata` e seus dados salvos.

## Como identificamos a causa

O cliente `Ragexe.exe` chamou `BCryptGetProperty` com `KeyLength` no login. A implementação do Wine usada pelo GE-Proton 11-14 retornava `STATUS_NOT_IMPLEMENTED`. O teste independente em [consulta.c](fontes/consulta.c) reproduziu a falha usando uma chave temporária gerada localmente.

O patch usa a quantidade de bits já registrada pelo Wine na chave. O valor 2048 aparece apenas no programa de teste. A correção não muda a chave, os algoritmos, os certificados, a validação de credenciais ou o GameGuard.

| Teste | Antes | Com o patch |
| --- | --- | --- |
| Consulta de tamanho em uma chave temporária de 2048 bits | `0xc0000002` | `0`, 2048 bits |
| Login com dados inválidos no ambiente de teste | Falha genérica de conexão | Usuário ou senha incorretos |

O segundo resultado confirma que o cliente avançou à validação de credenciais nesse ambiente. Outros motivos podem causar a mesma mensagem de conexão.

## Compilar a partir do código-fonte

Base: [ValveSoftware/wine, commit a47c73f](https://github.com/ValveSoftware/wine/tree/a47c73f52fd7b2efafc1c560710f3a5099ae51e0), usada pelo GE-Proton 11-14. A alteração está em [wine-rsa-keylength.patch](fontes/wine-rsa-keylength.patch). O arquivo de código-fonte completo `fontes/wine.tar.gz` acompanha o pacote da release. Em um clone do Git, `compilar.sh` baixa o mesmo arquivo e verifica o SHA-256 antes de extrair.

Use um ambiente Linux preparado para compilar o Wine, com GCC/G++, GNU Make, Autoconf, Flex, Bison, Perl, Python 3, `patch`, `tar`, `curl`, `pkg-config` e MinGW-w64 para i686 e x86_64. Dependências adicionais variam por distribuição. Na raiz do projeto:

```bash
bash fontes/compilar.sh
```

O resultado fica em `fontes/bcrypt-compilada.dll`. Para usá-lo, adicione `--compilada` logo após o caminho de `iniciar.py`, tanto na Steam quanto na preparação manual. Esse modo usa a sua compilação e cria uma cópia separada pelo hash. A soma do binário pode variar com a ferramenta e o horário da compilação.

### Teste local sem acessar o servidor

```bash
i686-w64-mingw32-gcc fontes/consulta.c -o fontes/consulta.exe -lbcrypt
```

O executável de 32 bits consulta uma chave temporária do próprio processo. Execute em um prefixo de teste com a versão de Wine que deseja conferir. O retorno do programa é zero quando recebe exatamente 2048 bits em quatro bytes. Para comparar automaticamente o GE original e a cópia preparada, use:

```bash
bash fontes/verificar.sh \
  "$HOME/.local/share/Steam/compatibilitytools.d/GE-Proton11-14" \
  "$HOME/.local/share/ro-keylength/GE-Proton11-14-v1"
```

Para relatar um problema, informe a distribuição, a versão do Proton, a etapa da falha e o resultado desse teste. Não publique senhas, e-mails, tokens, dumps nem logs completos.

## Licença

Wine e alterações: GNU LGPL 2.1 ou posterior. Os scripts e o teste deste pacote são distribuídos sob a mesma licença. Veja [LICENSE](LICENSE), [COPYING.LIB](COPYING.LIB) e [AUTHORS](AUTHORS). O pacote não distribui o jogo, o Proton completo nem arquivos da conta de quem realizou os testes.
