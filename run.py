from app import create_app

app = create_app('development')

if __name__ == '__main__':
    print('=' * 60)
    print('车辆调度管理系统')
    print('=' * 60)
    print('默认账号：')
    print('  管理员：admin / admin123')
    print('  调度员：dispatcher / 123456')
    print('  普通用户：user / 123456')
    print('=' * 60)
    print('请访问：http://localhost:5000')
    print('=' * 60)
    
    app.run(debug=True, host='0.0.0.0', port=5000)
