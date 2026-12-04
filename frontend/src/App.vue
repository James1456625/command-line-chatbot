<script setup>
import { computed, reactive, ref } from 'vue'

const totalStudents = 40
const today = new Date().toLocaleDateString('zh-CN')

const form = reactive({
  studentId: '',
  name: '',
  projectUrl: '',
  type: '个人主页',
  note: ''
})

const errors = reactive({
  studentId: false,
  name: false,
  projectUrl: false
})

const records = ref([])
let nextId = 1

const submittedCount = computed(() => records.value.length)
const missingCount = computed(() => totalStudents - submittedCount.value)
const rate = computed(() => Math.round((submittedCount.value / totalStudents) * 100))

const typeCounts = computed(() => ({
  个人主页: records.value.filter((record) => record.type === '个人主页').length,
  聊天机器人: records.value.filter((record) => record.type === '聊天机器人').length,
  其他: records.value.filter((record) => record.type === '其他').length
}))

function submitForm() {
  errors.studentId = form.studentId.length === 0
  errors.name = form.name.length === 0
  errors.projectUrl = form.projectUrl.length === 0

  if (errors.studentId || errors.name || errors.projectUrl) return

  records.value.push({
    id: nextId++,
    studentId: form.studentId,
    name: form.name,
    projectUrl: form.projectUrl,
    type: form.type,
    note: form.note
  })

  form.studentId = ''
  form.name = ''
  form.projectUrl = ''
  form.type = '个人主页'
  form.note = ''
}

function removeRecord(id) {
  records.value = records.value.filter((record) => record.id !== id)
}

function clearRecords() {
  if (records.value.length && confirm('确定要清空所有提交记录吗？')) {
    records.value = []
  }
}
</script>

<template>
  <main class="page-shell">
    <section class="board">
      <header class="header">
        <div>
          <p class="course">Web 前端开发 · 个人主页</p>
          <h1>班级作业提交板</h1>
        </div>
        <time>{{ today }}</time>
      </header>

      <div class="notice">
        <div v-html="'<p>请认真填写<strong>作业提交信息</strong>，提交后可随时删除或清空记录。</p>'"></div>
        <a href="https://cn.vuejs.org/" target="_blank" rel="noopener noreferrer">访问 Vue 中文文档</a>
      </div>

      <section class="card stats-card">
        <div class="stats">
          <div><strong>{{ submittedCount }}</strong><span>已提交</span></div>
          <div><strong>{{ missingCount }}</strong><span>未提交</span></div>
          <div><strong>{{ rate }}%</strong><span>完成率</span></div>
        </div>

        <div class="progress-track">
          <div
            class="progress-bar"
            :class="{ done: rate >= 100, doing: rate > 0 && rate < 100 }"
            :style="{ width: rate + '%' }"
          ></div>
        </div>

        <p class="progress-status">
          <span v-if="rate >= 100">全部提交完成</span>
          <span v-else-if="rate > 0">正在提交中</span>
          <span v-else>暂未开始提交</span>
        </p>
        <p v-show="submittedCount > 0" class="submitted-tip">已有人提交作业</p>

        <div class="type-stats">
          <div><span>个人主页</span><strong>{{ typeCounts['个人主页'] }}</strong></div>
          <div><span>聊天机器人</span><strong>{{ typeCounts['聊天机器人'] }}</strong></div>
          <div><span>其他</span><strong>{{ typeCounts['其他'] }}</strong></div>
        </div>
      </section>

      <section class="card form-card">
        <h2>提交作业</h2>
        <form @submit.prevent="submitForm">
          <div class="field">
            <label for="student-id">学号 <b>*</b></label>
            <input id="student-id" v-model.trim="form.studentId" type="text" placeholder="请输入学号">
            <p v-if="errors.studentId" class="error">请输入学号</p>
          </div>

          <div class="field">
            <label for="name">姓名 <b>*</b></label>
            <input id="name" v-model.trim="form.name" type="text" placeholder="请输入姓名">
            <p v-if="errors.name" class="error">请输入姓名</p>
          </div>

          <div class="field">
            <label for="project-url">项目地址 <b>*</b></label>
            <input id="project-url" v-model.trim="form.projectUrl" type="url" placeholder="https://...">
            <p v-if="errors.projectUrl" class="error">请输入项目地址</p>
          </div>

          <div class="field">
            <label for="work-type">作业类型</label>
            <select id="work-type" v-model="form.type">
              <option>个人主页</option>
              <option>聊天机器人</option>
              <option>其他</option>
            </select>
          </div>

          <div class="field">
            <div class="label-row">
              <label for="note">备注（选填）</label>
              <span>{{ form.note.length }}/100</span>
            </div>
            <textarea id="note" v-model="form.note" maxlength="100" placeholder="补充说明（最多 100 字）"></textarea>
          </div>

          <button class="submit-button" type="submit">提交作业</button>
        </form>
      </section>

      <section class="card records-card">
        <div class="list-header">
          <h2>提交记录</h2>
          <button class="clear-button" type="button" @click="clearRecords">清空</button>
        </div>

        <ul v-if="records.length" class="record-list">
          <li v-for="record in records" :key="record.id" class="record-item">
            <div class="record-main">
              <div class="record-title">
                <strong>{{ record.name }}</strong>
                <span>{{ record.studentId }}</span>
                <em>{{ record.type }}</em>
              </div>
              <a :href="record.projectUrl" target="_blank" rel="noopener noreferrer">{{ record.projectUrl }}</a>
              <p v-if="record.note" class="record-note">备注：{{ record.note }}</p>
            </div>
            <button type="button" class="delete-button" @click="removeRecord(record.id)">删除</button>
          </li>
        </ul>
        <p v-else class="empty">暂无提交记录</p>
      </section>
    </section>
  </main>
</template>

<style scoped>
.page-shell {
  min-height: 100vh;
  padding: 32px 16px 48px;
  background: linear-gradient(145deg, #eef4ff 0%, #f8fbff 100%);
}

.board {
  max-width: 720px;
  margin: 0 auto;
}

.header {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 18px;
}

.course {
  color: #64748b;
  font-size: 14px;
}

h1 {
  color: #1e293b;
  font-size: clamp(28px, 7vw, 40px);
  line-height: 1.2;
}

.header time {
  color: #475569;
  white-space: nowrap;
}

.notice {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 16px;
  padding: 12px 14px;
  border: 1px solid #bfdbfe;
  border-radius: 10px;
  background: #eff6ff;
  color: #334155;
}

.notice a {
  flex-shrink: 0;
  color: #2563eb;
  font-weight: 700;
}

.card {
  margin-bottom: 16px;
  padding: 20px;
  border: 1px solid #e2e8f0;
  border-radius: 14px;
  background: #fff;
  box-shadow: 0 8px 24px rgba(51, 65, 85, 0.08);
}

.stats {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 10px;
}

.stats div {
  text-align: center;
}

.stats strong {
  display: block;
  color: #2563eb;
  font-size: 28px;
}

.stats span {
  color: #64748b;
}

.progress-track {
  height: 10px;
  margin-top: 16px;
  overflow: hidden;
  border-radius: 999px;
  background: #e2e8f0;
}

.progress-bar {
  height: 100%;
  border-radius: inherit;
  background: #60a5fa;
  transition: width 0.35s ease;
}

.progress-bar.done {
  background: #22c55e;
}

.progress-bar.doing {
  background: #3b82f6;
}

.progress-status,
.submitted-tip {
  margin-top: 8px;
  color: #475569;
  text-align: center;
}

.submitted-tip {
  color: #16a34a;
  font-weight: 700;
}

.type-stats {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 8px;
  margin-top: 14px;
}

.type-stats div {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 8px 10px;
  border-radius: 8px;
  background: #f8fafc;
}

.type-stats strong {
  color: #2563eb;
}

h2 {
  margin-bottom: 14px;
  color: #1e293b;
  font-size: 20px;
}

.field {
  margin-bottom: 14px;
}

.field label {
  display: inline-block;
  margin-bottom: 6px;
  color: #334155;
  font-weight: 700;
}

.field b {
  color: #dc2626;
}

.label-row {
  display: flex;
  justify-content: space-between;
}

.label-row span {
  color: #64748b;
  font-size: 13px;
}

input,
select,
textarea {
  width: 100%;
  padding: 10px 12px;
  border: 1px solid #cbd5e1;
  border-radius: 8px;
  outline: none;
  background: #fff;
  color: #1e293b;
  transition: border-color 0.2s, box-shadow 0.2s;
}

textarea {
  min-height: 86px;
  resize: vertical;
}

input:hover,
select:hover,
textarea:hover {
  border-color: #94a3b8;
}

input:focus,
select:focus,
textarea:focus {
  border-color: #3b82f6;
  box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.14);
}

.error {
  margin-top: 5px;
  color: #dc2626;
  font-size: 13px;
}

.submit-button,
.clear-button,
.delete-button {
  border: 0;
  border-radius: 8px;
  cursor: pointer;
  transition: background 0.2s, transform 0.2s;
}

.submit-button {
  width: 100%;
  padding: 11px;
  background: #2563eb;
  color: #fff;
  font-weight: 700;
}

.submit-button:hover {
  background: #1d4ed8;
}

.submit-button:active,
.clear-button:active,
.delete-button:active {
  transform: translateY(1px);
}

.list-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.list-header h2 {
  margin-bottom: 0;
}

.clear-button {
  padding: 7px 12px;
  background: #fee2e2;
  color: #b91c1c;
}

.clear-button:hover {
  background: #fecaca;
}

.record-list {
  margin: 14px 0 0;
  padding: 0;
  list-style: none;
}

.record-item {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
  padding: 14px 0;
  border-top: 1px solid #e2e8f0;
}

.record-main {
  min-width: 0;
}

.record-title {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
}

.record-title span {
  color: #64748b;
}

.record-title em {
  padding: 2px 7px;
  border-radius: 999px;
  background: #dbeafe;
  color: #1d4ed8;
  font-size: 12px;
  font-style: normal;
}

.record-main a {
  display: inline-block;
  max-width: 100%;
  margin-top: 5px;
  overflow-wrap: anywhere;
  color: #2563eb;
}

.record-main a:hover {
  text-decoration: underline;
}

.record-note {
  margin-top: 6px;
  color: #64748b;
}

.delete-button {
  flex-shrink: 0;
  padding: 7px 10px;
  background: #f1f5f9;
  color: #475569;
}

.delete-button:hover {
  background: #e2e8f0;
}

.empty {
  margin-top: 14px;
  padding: 28px 10px;
  border-radius: 8px;
  background: #f8fafc;
  color: #94a3b8;
  text-align: center;
}

@media (max-width: 520px) {
  .page-shell {
    padding: 20px 10px 36px;
  }

  .header,
  .notice {
    align-items: flex-start;
    flex-direction: column;
  }

  .card {
    padding: 16px;
  }

  .type-stats {
    grid-template-columns: 1fr;
  }

  .record-item {
    flex-direction: column;
  }
}
</style>
