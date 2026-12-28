# Stack Name → Page ID Mapping

Stacks database: `29d27120-1743-81bf-858c-000bfd8deb6e`

Used for `Stacks` relation property (`QklW`) in Tasks database.

| Stack Display Name | Page ID | Category | Status |
|-------------------|---------|----------|--------|
| Ws Computer Vision | `3cf27120-1743-8092-beb8-cddba2034417` | Academic | Planning |
| MPP Gen AI | `3e427120-1743-802f-8ee0-dc0ac6f480f5` | — | Planning |
| MPP Digital Marketing | `3cf27120-1743-8056-8fda-d7a7ac20affc` | — | Planning |
| Research Team | `3ba27120-1743-801b-acb4-c92edef789bd` | Non-Academic | Planning |
| Personal | `39527120-1743-8006-b113-f4f723d479f6` | Non-Academic | Planning |
| Fovene | `32327120-1743-8040-86c3-eb9db4350304` | Non-Academic | On Hold |
| Final Task | `32327120-1743-8063-a670-e75796bea5fb` | Academic | Active |
| Diskominfo Internship | `32327120-1743-80b8-844d-ea8089b98b80` | Non-Academic | Completed |

## Aliases (case-insensitive, used in wrapper script)

| Alias | Maps To |
|-------|---------|
| `computer vision` | Ws Computer Vision |
| `ws computer vision` | Ws Computer Vision |
| `mpp gen ai` | MPP Gen AI |
| `mpp digital marketing` | MPP Digital Marketing |
| `research team` | Research Team |
| `personal` | Personal |
| `fovene` | Fovene |
| `final task` | Final Task |
| `diskominfo internship` | Diskominfo Internship |

## Adding New Stacks

Query the Stacks database:
```bash
NOTION_API_TOKEN=$NOTION_API_KEY NOTION_KEYRING=0 ntn api v1/data_sources/29d27120-1743-81bf-858c-000bfd8deb6e/query -X POST
```

Extract `id` and `properties.Stacks.title[0].plain_text` from results, add to `STACK_MAP` in `scripts/task-create.sh`.