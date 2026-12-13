# Ventilador Arno VX13 no Home Assistant

[English](README.md) · [Protocolo RF](PROTOCOL.md) · [Diagnóstico](TROUBLESHOOTING.md)

Gere um cartão com **19 botões para cada ventilador de teto Arno Ultimate VX13**. O script gera os comandos no seu computador. O Home Assistant envia cada comando pela rede local ao controle universal, que transmite o sinal de rádio para o ventilador.

**Créditos a [@josepetridelima](https://github.com/josepetridelima) pela [pesquisa do protocolo RF do Arno VX13](https://github.com/josepetridelima/Decodifica-o-RF-do-controle-remoto-Arno-para-automa-o-residencia).** As medições publicadas permitiram identificar o endereço, os comandos e a duração dos pulsos. Este projeto aplica a pesquisa ao formato RF v2 da Tuya e ao Home Assistant.

## O que você precisa

- Arno Ultimate VX13 com controle físico funcionando e quatro chavinhas no compartimento das pilhas.
- Controle universal RF de 433,92 MHz compatível. Usamos o **Nova Digital RM6 Pro** com o perfil **S11+ IR/RF** na integração [Tuya Local](https://github.com/make-all/tuya-local#irrf-blasters). Outros modelos podem funcionar de forma diferente.
- Entidade `remote.` da Tuya Local que aceite comandos `rf:`. Confira o ID em **Configurações → Dispositivos e serviços → Entidades**. O pareamento inicial ou a obtenção da chave local pode depender da nuvem da Tuya. O envio dos comandos usa a rede local.
- Python 3.9 ou mais recente. O gerador funciona sem internet e não requer pacotes adicionais.

## Comece pela luz

1. Perto do controle universal, confirme qual luz responde ao controle físico. Sem mover as chavinhas, leia as posições **1, 2, 3 e 4**, nessa ordem. Use `1` para a posição voltada para **ON** e `0` para a posição oposta.
2. Baixe o projeto ou use os comandos abaixo. No exemplo, apenas a chave **1** está em ON. Ajuste as posições, o nome e a entidade do controle universal.

```sh
git clone https://github.com/LuizFmdr/arno-fan-home-assistant.git
cd arno-fan-home-assistant
python3 generate.py --dip 1000 --name ventilador_escritorio --entity remote.meu_rm6
```

3. Abra `output/ventilador_escritorio/light-test.yaml`. Em **Ferramentas do desenvolvedor → Ações**, mude para o modo YAML, cole o conteúdo e execute uma vez. Confira se apenas a luz do cômodo escolhido mudou.
4. No painel do Home Assistant, escolha **Editar → Adicionar cartão → Manual**. Cole o conteúdo de `dashboard.yaml` da mesma pasta e salve. O arquivo representa um cartão. Quando for seguro, teste **Vel. 3** e depois **Parar vento**.

O gerador só grava arquivos. Não envia sinais, não muda o pareamento e não altera os arquivos internos do Home Assistant. O cartão envia um comando por toque e não recebe o estado do ventilador.

## Dois ventiladores no mesmo controle universal

Gere um cartão por cômodo. O endereço vem das chavinhas. O nome identifica o cartão e a pasta de saída.

```sh
python3 generate.py --dip 0000 --name ventilador_sala --entity remote.meu_rm6
python3 generate.py --dip 1000 --name ventilador_escritorio --entity remote.meu_rm6
```

Se a pasta já existir, escolha outra com `--out nova_pasta`. Se os dois controles físicos acionarem o mesmo ventilador, resolva o pareamento antes de gerar os cartões.

## Comandos disponíveis

- Liga / desliga, luz e parada do vento
- Velocidades 1 a 6
- Brisa, reversão, Verano e dormir (ZZZ)
- Temporizador de 1, 2, 4, 6 ou 8 horas e cancelamento

Para automações, copie a ação de `light-test.yaml` e substitua o valor `rf:…` pelo valor desejado de `codes.json`. Para parar o ventilador use `desligar_vento`. O botão de liga/desliga pode ligar um ventilador que já estava parado. Os nomes do JSON não são cadastrados na integração.

## O que foi testado

Dois VX13 com endereços diferentes responderam a liga/desliga, velocidades 2 e 3 e Parar vento. Também confirmamos a luz no segundo ventilador. Esses testes usaram tempos medidos em capturas reais. **Os tempos sintéticos do gerador foram verificados apenas por software.** Se necessário, [use suas próprias capturas](PROTOCOL.md#using-your-own-timings).

As outras funções ainda precisam de testes físicos. As velocidades 4 a 6 seguem a ordem da pesquisa original. O pulso final de Dormir é incerto. Se o pulso curto falhar, acrescente `--long-sleep --out alternativo` ao comando para gerar outro cartão com pulso longo. Teste uma opção por vez.

## Se o cômodo errado responder

No nosso teste, o app informou que aprendeu o sinal, mas o botão de energia salvo era uma cópia exata da velocidade 2 de outro ventilador. Confira os controles físicos e as chavinhas antes de alterar qualquer pareamento. Uma frequência comum de 433,92 MHz permite que os dois ventiladores recebam sinais. O endereço distingue os cômodos.

Em relatos públicos, informe o modelo do controle universal, a versão da integração e o resultado. Mantenha credenciais, identificadores, sinais capturados e backups em sigilo.
