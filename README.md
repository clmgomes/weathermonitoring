# Monitor de granizo (experimental)

Verifica as próximas 6 horas a cada 30 minutos e avisa quando o índice chega ao limite (padrão 6 de 10).
O índice não é validado nem substitui os avisos do INMET e da Defesa Civil.

## Instalação
1. Crie um repositório no GitHub e envie `monitor.py`.
2. Em **Add file > Create new file**, use o nome `.github/workflows/monitor.yml` e cole o conteúdo de `monitor.yml`.
3. Em **Settings > Secrets and variables > Actions**, crie os segredos:
   - `LAT` e `LON` (com ponto decimal, ex.: -29.168 e -51.179)
   - E-mail (Gmail): `EMAIL_USER`, `EMAIL_PASS` (senha de app, exige verificação em duas etapas) e `EMAIL_TO`
   - WhatsApp: `WHATS_PHONE` (ex.: +5554999999999) e `WHATS_APIKEY`
4. Opcional: crie a variável `LIMITE`.
5. Em **Actions > Monitor de granizo > Run workflow**, marque o teste e confira se a mensagem chegou.

Para a chave do WhatsApp, siga https://www.callmebot.com/blog/free-api-whatsapp-messages/
