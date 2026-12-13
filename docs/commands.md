# 助学笺 · 高校奖学金检索与补件接口字段

`POST /login` 接收 role 和 password，取返回的 token 写入 `Authorization: Bearer <token>`。默认会话一小时。`GET /catalog` 列出请求字段。输入不接受多余字段。`list` 是非空字符串的数组，可为空数组。`dict` 是 JSON 对象。时间值由上游提供，示例按同一业务时间基准重放。

`POST /actions/<命令>` 支持可选的 `Idempotency-Key` 与十进制版本头 `If-Match`。同一角色的请求号不可更换内容，重试返回首次提交的回执。读取最新值请查 `GET /records/<表名>?id=<主键>`。省略 id 返回分页结果，支持 limit、after 偏移和 URL 编码的 where 等值过滤 JSON。`GET /history/<表名>?id=<主键>&after=0` 返回版本序列。`GET /changes?after=0` 返回字段差异，后续传入 cursor。viewer 可查当前记录、历史和变更。

### 资助条件入索

`POST /actions/announce`

请求字段为 grant_id (str)，majors (list)，grades (list)，min_score (int)，documents (list)，closes (int)，yuan (int)。首字段 `grant_id` 是记录标识。响应保留经业务处理的字段，返回版本号 `rev`，结果关注buckets。

常见拒绝代码包括 `incomplete_policy`、`has_submissions`、`bad_grade`、`bad_limits`、`duplicate_evidence`。

```json
{
  "grant_id": "G",
  "majors": [
    "*"
  ],
  "grades": [
    "2",
    "3"
  ],
  "min_score": 80,
  "documents": [
    "成绩单"
  ],
  "closes": 60,
  "yuan": 4000
}
```

### 在籍资格

`POST /actions/enrol`

请求字段为 student (str)，major (str)，grade (str)，score (int)，enrolled (bool)。首字段 `student` 是记录标识。响应保留经业务处理的字段，返回版本号 `rev`，结果关注原始字段。

常见拒绝代码包括 `bad_enrolment`、`bad_score`、`grade_regression`。

```json
{
  "student": "S",
  "major": "水利",
  "grade": "2",
  "score": 83,
  "enrolled": true
}
```

### 材料补交复核

`POST /actions/review`

请求字段为 file_id (str)，student (str)，document (str)，accepted (bool)，explanation (str)。首字段 `file_id` 是记录标识。响应保留经业务处理的字段，返回版本号 `rev`，结果关注student_rev。

常见拒绝代码包括 `inactive_student`、`unlisted_doc`、`file_owner`、`update_existing_file`。

```json
{
  "file_id": "M",
  "student": "S",
  "document": "成绩单",
  "accepted": false,
  "explanation": "缺盖章"
}
```

### 资助缺件检索

`POST /actions/find`

请求字段为 lookup (str)，student (str)，day (int)。首字段 `lookup` 是记录标识。响应保留经业务处理的字段，返回版本号 `rev`，结果关注picks、pending、versions、student_rev。

常见拒绝代码包括 `lookup_frozen`。

```json
{
  "lookup": "q",
  "student": "S",
  "day": 40
}
```

### 申报封装

`POST /actions/submit`

请求字段为 application (str)，lookup (str)，grant_id (str)，day (int)。首字段 `application` 是记录标识。响应保留经业务处理的字段，返回版本号 `rev`，结果关注student、files、amount。

常见拒绝代码包括 `not_recommended`、`refresh_eligibility`、`window_closed`、`missing_evidence`、`duplicate_application`。

```json
{
  "application": "a",
  "lookup": "p",
  "grant_id": "G",
  "day": 45
}
```
