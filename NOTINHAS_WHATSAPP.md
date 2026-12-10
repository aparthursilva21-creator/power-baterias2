# Comprovantes PDF pelo WhatsApp

Não exige API do WhatsApp, chave nova, bucket, link de comprovante ou qualquer alteração no Supabase existente.

## Celular
Após registrar a venda, tocar em Compartilhar notinha em PDF. Escolher o WhatsApp Business e o destinatário; conferir o arquivo e enviar. A disponibilidade depende do navegador, do sistema operacional e das permissões de compartilhamento. A mensagem pode não acompanhar o documento, dependendo do aplicativo.

## Computador ou alternativa no celular
Baixar o comprovante PDF, digitar o número do cliente com DDD e abrir a conversa com a mensagem pronta. Anexar o PDF manualmente antes de enviar. O recurso clique para conversa do WhatsApp não aceita anexos.

O WhatsApp utiliza a conta ativa no dispositivo. O vendedor precisa conferir conta e destinatário. O sistema não confirma entrega. A tela também está disponível no histórico administrativo.

## Testes antes da publicação
- Usar ambiente isolado e comprovante fictício: validar que estoque baixa uma única vez, que o modal não registra outra venda ao preencher telefone e que PDF abre corretamente.
- Testar número com DDD, +55, número inválido.
- Testar WhatsApp Web/desktop e compartilhamento em iPhone e Android. Se indisponível, usar download e anexação.
- Conferir histórico administrativo e permissões existentes.
- Não usar dados reais de clientes no teste.

Não há alteração de banco de dados. A branch não altera a versão oficial até ser integrada à main.
