# Notinhas pelo WhatsApp (sem API do WhatsApp)

O modal de comprovante é usado tanto na conclusão da venda quanto no histórico administrativo. O remetente é a conta do WhatsApp ativa no dispositivo, não a conta do sistema. O vendedor deve conferir a conta e o telefone do destinatário.

## Sem configuração
- Baixar PDF continua disponível.
- Compartilhamento nativo do arquivo, se o navegador e iframe permitirem; o vendedor seleciona WhatsApp Business e destinatário.
- Abrir conversa com mensagem pronta pelo número indicado, sem anexar automaticamente o arquivo.

## Link temporário (opcional, ainda não ativado)
O projeto Supabase utilizado em app.py precisa estar acessível para configurar e testar esta etapa. Não usar o projeto Power × WS.
1. Criar bucket privado `comprovantes-whatsapp`, permitido apenas PDF. Nunca criar bucket público.
2. Criar usuário técnico exclusivo no Supabase Auth, com senha forte. Não usar service_role. Configurar políticas limitadas ao UUID desse usuário. Revisar todas as políticas existentes para garantir que anon e outros usuários não tenham acesso ao bucket. Exemplo de SQL (substituir UUID, revisar antes de executar):
```sql
create policy "notinhas_tecnico_bucket_select"
on storage.buckets for select to authenticated
using (id = 'comprovantes-whatsapp' and (select auth.uid()) = 'UUID-DO-USUARIO-TECNICO'::uuid);

create policy "notinhas_tecnico_objects_insert"
on storage.objects for insert to authenticated
with check (bucket_id = 'comprovantes-whatsapp' and (select auth.uid()) = 'UUID-DO-USUARIO-TECNICO'::uuid);

create policy "notinhas_tecnico_objects_select"
on storage.objects for select to authenticated
using (bucket_id = 'comprovantes-whatsapp' and (select auth.uid()) = 'UUID-DO-USUARIO-TECNICO'::uuid);

create policy "notinhas_tecnico_objects_delete"
on storage.objects for delete to authenticated
using (bucket_id = 'comprovantes-whatsapp' and (select auth.uid()) = 'UUID-DO-USUARIO-TECNICO'::uuid);
```
3. Configurar apenas no ambiente privado do servidor Streamlit (Secrets ou variáveis de ambiente): `NOTINHA_STORAGE_EMAIL` e `NOTINHA_STORAGE_PASSWORD`. Nunca colocar no GitHub.
4. Revisar autenticação do app existente: as credenciais de vendedores estão hoje no código; trocar senhas e migrá-las para armazenamento seguro antes de habilitar upload de documentos reais.
5. Testar com comprovante fictício: confirmar que o bucket é privado, link sem assinatura falha, link assinado funciona e conta anônima não pode listar ou enviar arquivos. Testar também expiração.
6. Configurar limpeza periódica dos objetos expirados usando Storage API (não deletar diretamente da tabela storage.objects). O link expira em 24h, mas a expiração não exclui o arquivo. Monitorar limites gratuitos de armazenamento e tráfego.

## Testes manuais antes de publicar
- Venda de teste em ambiente isolado: estoque baixa uma vez; modal mantém download ao preencher telefone; cancelar/fechar não cria nova venda.
- Telefone local com DDD, +55, inválido; confirmação de conta ativa.
- WhatsApp Web no PC, Android e iPhone; compartilhamento nativo pode não estar disponível.
- Reabrir comprovante no histórico ADM e editar venda: link anterior não deve ser reaproveitado na interface.
- Não alegar confirmação de entrega: o clique só abre WhatsApp.
- Verificar geração do PDF existente e testar login/saída e permissões dos vendedores.

Nenhuma alteração de banco ou implantação em produção faz parte desta branch.
