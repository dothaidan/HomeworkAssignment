
## 1) Yêu cầu
- Docker + Docker Compose.
- Nếu chạy không Docker: cần RDKit đã cài và PostgreSQL (hoặc tự cung cấp `DATABASE_URL`).

## 2) Chạy với Docker
```bash
docker-compose up --build
```
- API: http://localhost:8000
- Postgres (compose): user/pass `lifeai/lifeai`, db `lifeai`, host port 5432
- Dữ liệu DB: volume `pgdata`

## 3) Chạy local (không Docker)

**Khuyến khích sử dụng môi trường ảo CONDA (miniconda)**
```bash
pip install -r requirements.txt  
conda install -y -c conda-forge rdkit
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

## 4) API Documentation

**Khuyến khích sử dụng Swagger UI** để xem và test API:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

### Các API Endpoints chính
- `POST /runs` - Khởi tạo run mới 
- `GET /runs/{id}` - Xem trạng thái run
- `GET /runs/{id}/results` - Lấy danh sách molecules đã pass, sắp xếp theo score
- `GET /runs/{id}/trace` - Lấy trace hoạt động của agents/tools

### Ví dụ sử dụng với curl
```bash
curl -X POST http://localhost:8000/runs \
  -H "Content-Type: application/json" \
  -d '{
  "objective": "Generate drug-like molecules; maximize QED; <= 1 violation",
  "seeds": [
    "CCOc1ccc2nc(S(N)(=O)=O)sc2c1",
    "CCN1C(=O)NC(c2ccccc2)C1=O"
  ],
  "plan": {
    "rounds": 2,
    "candidates_per_round": 20,
    "top_k": 5
  },
  "filters": {
    "mw_max": 500,
    "logp_max": 5,
    "hbd_max": 5,
    "hba_max": 10,
    "tpsa_max": 140,
    "max_violations": 1
  }
}
'
```
Nhận `id` run, sau đó:
```bash
curl http://localhost:8000/runs/<id>
curl http://localhost:8000/runs/<id>/results
curl http://localhost:8000/runs/<id>/trace
```
