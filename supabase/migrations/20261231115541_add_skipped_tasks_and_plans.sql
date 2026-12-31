alter table public.tasks
  drop constraint tasks_status_check,
  add constraint tasks_status_check check (status in ('pending', 'done', 'skipped'));

alter table public.messages
  add column plan jsonb,
  add constraint messages_plan_check
    check (plan is null or (role = 'assistant' and jsonb_typeof(plan) = 'object'));
