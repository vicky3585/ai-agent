
FROM node:18-alpine

WORKDIR /app

COPY package*.json ./
RUN npm ci --only=production

COPY backend ./backend

EXPOSE 3000

CMD ["npm", "start"]
